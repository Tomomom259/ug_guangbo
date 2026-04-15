from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from itemadapter import ItemAdapter
from scrapy.exceptions import DropItem

from ug_guangbo.dedup import band_keys, is_near_duplicate, simhash_hex
from ug_guangbo.text_utils import compute_exact_hash


class JsonlCorpusPipeline:
    def __init__(
        self,
        output_path: str,
        state_db_path: str,
        near_duplicate_hamming_distance: int = 3,
        simhash_band_count: int = 4,
    ) -> None:
        self.output_path = Path(output_path)
        self.state_db_path = Path(state_db_path)
        self.near_duplicate_hamming_distance = near_duplicate_hamming_distance
        self.simhash_band_count = simhash_band_count
        self.output_file = None
        self.connection: sqlite3.Connection | None = None
        self.stats = None

    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls(
            output_path=crawler.settings.get("OUTPUT_JSONL_PATH"),
            state_db_path=crawler.settings.get("STATE_DB_PATH"),
        )
        pipeline.stats = crawler.stats
        return pipeline

    def open_spider(self, spider=None) -> None:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_db_path.parent.mkdir(parents=True, exist_ok=True)

        self.output_file = self.output_path.open("a", encoding="utf-8")
        self.connection = sqlite3.connect(self.state_db_path)
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS seen_urls (
                normalized_url TEXT PRIMARY KEY,
                first_seen_at TEXT NOT NULL
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS exact_docs (
                exact_hash TEXT PRIMARY KEY,
                normalized_url TEXT NOT NULL,
                first_seen_at TEXT NOT NULL
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS near_docs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                normalized_url TEXT NOT NULL,
                simhash_hex TEXT NOT NULL,
                text_length INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS near_doc_bands (
                band_key TEXT NOT NULL,
                doc_id INTEGER NOT NULL,
                PRIMARY KEY (band_key, doc_id),
                FOREIGN KEY (doc_id) REFERENCES near_docs (id)
            )
            """
        )
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_near_doc_bands_band_key ON near_doc_bands (band_key)"
        )
        self.connection.commit()

    def close_spider(self, spider=None) -> None:
        if self.output_file is not None:
            self.output_file.close()
        if self.connection is not None:
            self.connection.close()

    def process_item(self, item, spider=None):
        if self.connection is None or self.output_file is None:
            raise RuntimeError("Pipeline storage is not initialized.")

        adapter = ItemAdapter(item)
        cleaned_text = adapter.get("cleaned_text", "")
        normalized_url = adapter["normalized_url"]
        timestamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

        if not cleaned_text:
            self._inc_stat("documents/dropped_empty_cleaned_text")
            raise DropItem(f"Empty cleaned_text: {normalized_url}")

        if not self._register_url(normalized_url, timestamp):
            self._inc_stat("documents/dropped_duplicate_url")
            raise DropItem(f"Duplicate normalized URL: {normalized_url}", log_level="INFO")
        self.connection.commit()

        exact_hash = compute_exact_hash(cleaned_text)
        if not self._register_exact_hash(exact_hash, normalized_url, timestamp):
            self._inc_stat("documents/dropped_duplicate_exact")
            existing_url = self._lookup_exact_hash_owner(exact_hash)
            if existing_url and existing_url != normalized_url:
                message = f"Duplicate cleaned_text hash: {normalized_url} (same as {existing_url})"
            else:
                message = f"Duplicate cleaned_text hash: {normalized_url}"
            raise DropItem(message, log_level="INFO")
        self.connection.commit()
        self._inc_stat("documents/exact_deduped")

        simhash_value = simhash_hex(cleaned_text)
        if self._exists_near_duplicate(simhash_value, len(cleaned_text)):
            self._inc_stat("documents/dropped_duplicate_near")
            raise DropItem(f"Near duplicate cleaned_text: {normalized_url}", log_level="INFO")

        self._store_near_document(normalized_url, simhash_value, len(cleaned_text), timestamp)
        self.connection.commit()
        self._inc_stat("documents/near_deduped")

        output_record = {
            "url": adapter["url"],
            "normalized_url": normalized_url,
            "title": adapter.get("title", ""),
            "publish_time": adapter.get("publish_time", ""),
            "extracted_text": adapter.get("extracted_text", ""),
            "cleaned_text": cleaned_text,
        }
        json.dump(output_record, self.output_file, ensure_ascii=False)
        self.output_file.write("\n")
        self.output_file.flush()
        return item

    def _register_url(self, normalized_url: str, timestamp: str) -> bool:
        cursor = self.connection.execute(
            """
            INSERT OR IGNORE INTO seen_urls (normalized_url, first_seen_at)
            VALUES (?, ?)
            """,
            (normalized_url, timestamp),
        )
        return cursor.rowcount == 1

    def _register_exact_hash(self, exact_hash: str, normalized_url: str, timestamp: str) -> bool:
        cursor = self.connection.execute(
            """
            INSERT OR IGNORE INTO exact_docs (exact_hash, normalized_url, first_seen_at)
            VALUES (?, ?, ?)
            """,
            (exact_hash, normalized_url, timestamp),
        )
        return cursor.rowcount == 1

    def _lookup_exact_hash_owner(self, exact_hash: str) -> str:
        cursor = self.connection.execute(
            """
            SELECT normalized_url
            FROM exact_docs
            WHERE exact_hash = ?
            """,
            (exact_hash,),
        )
        row = cursor.fetchone()
        return row[0] if row else ""

    def _exists_near_duplicate(self, simhash_value: str, text_length: int) -> bool:
        candidate_rows = self._load_near_duplicate_candidates(simhash_value)
        return is_near_duplicate(
            simhash_value,
            text_length,
            candidate_rows,
            threshold=self.near_duplicate_hamming_distance,
        )

    def _load_near_duplicate_candidates(self, simhash_value: str) -> list[tuple[str, int]]:
        keys = band_keys(simhash_value, band_count=self.simhash_band_count)
        placeholders = ", ".join("?" for _ in keys)
        cursor = self.connection.execute(
            f"""
            SELECT DISTINCT d.simhash_hex, d.text_length
            FROM near_doc_bands b
            JOIN near_docs d ON d.id = b.doc_id
            WHERE b.band_key IN ({placeholders})
            """,
            keys,
        )
        return [(row[0], row[1]) for row in cursor.fetchall()]

    def _store_near_document(
        self,
        normalized_url: str,
        simhash_value: str,
        text_length: int,
        timestamp: str,
    ) -> None:
        cursor = self.connection.execute(
            """
            INSERT INTO near_docs (normalized_url, simhash_hex, text_length, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (normalized_url, simhash_value, text_length, timestamp),
        )
        doc_id = cursor.lastrowid
        for band_key in band_keys(simhash_value, band_count=self.simhash_band_count):
            self.connection.execute(
                """
                INSERT OR IGNORE INTO near_doc_bands (band_key, doc_id)
                VALUES (?, ?)
                """,
                (band_key, doc_id),
            )

    def _inc_stat(self, key: str) -> None:
        if self.stats is not None:
            self.stats.inc_value(key)
