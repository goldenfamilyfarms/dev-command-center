"""Packet Library Scanner — recursively indexes books and chapters.

Supports two modes:
1. Local filesystem scan (for OneDrive sync'd folders)
2. Microsoft Graph API scan (for direct OneDrive access without sync)

Usage:
    scanner = LibraryScanner("/path/to/packt_library")
    index = scanner.scan()
    scanner.save_index(index, "outputs/library_index.json")
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path


@dataclass
class ChapterEntry:
    book_title: str
    chapter_title: str
    chapter_number: int | None
    file_path: str
    file_type: str
    file_size_kb: int
    file_hash: str
    domains: list[str] = field(default_factory=list)
    collection: str = ""


@dataclass
class BookEntry:
    title: str
    folder_path: str
    chapters: list[ChapterEntry] = field(default_factory=list)
    domains: list[str] = field(default_factory=list)
    chapter_count: int = 0


@dataclass
class LibraryIndex:
    scanned_at: str = ""
    root_path: str = ""
    book_count: int = 0
    chapter_count: int = 0
    books: list[BookEntry] = field(default_factory=list)


# Regex to extract chapter number from filenames like "Chapter 01 ...", "Ch1 ...", "chapter_1_..."
CHAPTER_NUM_RE = re.compile(r"(?:chapter|ch)[\s_-]*(\d+)", re.IGNORECASE)

# File extensions we care about
BOOK_EXTENSIONS = {".pdf", ".epub", ".mobi"}
CHAPTER_EXTENSIONS = {".pdf", ".md", ".html", ".txt"}


class LibraryScanner:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        if not self.root.exists():
            raise FileNotFoundError(f"Library path not found: {self.root}")

    def scan(self) -> LibraryIndex:
        index = LibraryIndex(
            scanned_at=datetime.now().isoformat(timespec="seconds"),
            root_path=str(self.root),
        )

        # Each top-level subfolder is a "book"
        for book_dir in sorted(self.root.iterdir()):
            if not book_dir.is_dir():
                # Top-level files (full book PDFs) — treat as single-chapter books
                if book_dir.suffix.lower() in BOOK_EXTENSIONS:
                    entry = self._single_file_book(book_dir)
                    index.books.append(entry)
                continue

            book = BookEntry(
                title=book_dir.name,
                folder_path=str(book_dir.relative_to(self.root)),
            )

            # Scan for chapter files inside the book folder
            for f in sorted(book_dir.rglob("*")):
                if f.is_file() and f.suffix.lower() in CHAPTER_EXTENSIONS:
                    chapter = self._parse_chapter(f, book.title)
                    book.chapters.append(chapter)

            book.chapter_count = len(book.chapters)
            if book.chapter_count > 0:
                index.books.append(book)

        index.book_count = len(index.books)
        index.chapter_count = sum(b.chapter_count for b in index.books)
        return index

    def _parse_chapter(self, path: Path, book_title: str) -> ChapterEntry:
        name = path.stem
        num_match = CHAPTER_NUM_RE.search(name)
        return ChapterEntry(
            book_title=book_title,
            chapter_title=name,
            chapter_number=int(num_match.group(1)) if num_match else None,
            file_path=str(path.relative_to(self.root)),
            file_type=path.suffix.lower().lstrip("."),
            file_size_kb=round(path.stat().st_size / 1024),
            file_hash=f"size:{path.stat().st_size}",
        )

    def _single_file_book(self, path: Path) -> BookEntry:
        chapter = ChapterEntry(
            book_title=path.stem,
            chapter_title=path.stem,
            chapter_number=None,
            file_path=str(path.relative_to(self.root)),
            file_type=path.suffix.lower().lstrip("."),
            file_size_kb=round(path.stat().st_size / 1024),
            file_hash=f"size:{path.stat().st_size}",
        )
        return BookEntry(
            title=path.stem,
            folder_path=str(path.parent.relative_to(self.root)),
            chapters=[chapter],
            chapter_count=1,
        )

    @staticmethod
    def _hash_file(path: Path, chunk_size: int = 8192) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(chunk_size):
                h.update(chunk)
        return h.hexdigest()[:16]

    @staticmethod
    def save_index(index: LibraryIndex, output_path: str | Path) -> Path:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(asdict(index), indent=2), encoding="utf-8")
        return p

    @staticmethod
    def save_csv(index: LibraryIndex, output_path: str | Path) -> Path:
        import csv
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "book_title", "chapter_title", "chapter_number",
                "file_path", "file_type", "file_size_kb", "file_hash", "domains",
            ])
            for book in index.books:
                for ch in book.chapters:
                    writer.writerow([
                        ch.book_title, ch.chapter_title, ch.chapter_number or "",
                        ch.file_path, ch.file_type, ch.file_size_kb, ch.file_hash,
                        "|".join(ch.domains),
                    ])
        return p
