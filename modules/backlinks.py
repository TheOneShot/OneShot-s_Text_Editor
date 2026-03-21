"""
Модуль для работы с обратными ссылками (backlinks) и графами знаний.
Module for managing backlinks and knowledge graph visualization.
"""

import os
import re
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from datetime import datetime
from collections import defaultdict, Counter

from PyQt6.QtWidgets import *
from PyQt6.QtWebEngineCore import *
from PyQt6.QtWebEngineWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *


# ═════════════════════════════════════════════════════════════════
# BacklinkNode — узел графа / graph node
# ═════════════════════════════════════════════════════════════════

class BacklinkNode:
    """
    Представление узла в графе связей с расширенными метаданными.
    A node in the knowledge graph with extended metadata.
    """

    def __init__(self, file_path: str):
        # ── Идентификация / Identity ───────────────────────────────
        self.file_path = file_path
        self.name      = os.path.splitext(os.path.basename(file_path))[0]

        # ── Связи / Connections ────────────────────────────────────
        self.outgoing_links: Set[str] = set()
        self.incoming_links: Set[str] = set()
        self.tags:           Set[str] = set()
        self.aliases:        Set[str] = set()

        # ── Расширенные метаданные файла / Extended file metadata ──
        self.word_count:    int             = 0
        self.created_date:  Optional[datetime] = None
        self.modified_date: Optional[datetime] = None
        self.file_size:     int             = 0
        self.yaml_metadata: Dict            = {}
        self.headers:       List[str]       = []
        self.code_blocks:   int             = 0
        self.images:        int             = 0
        self.checksum:      str             = ""

        # ── Граф-метрики / Graph metrics ───────────────────────────
        self.degree_centrality: float        = 0.0
        self.pagerank:          float        = 0.0
        self.cluster_id:        Optional[int] = None

    def add_outgoing(self, target: str):
        """Добавляет исходящую ссылку. / Adds an outgoing link."""
        self.outgoing_links.add(target)

    def add_incoming(self, source: str):
        """Добавляет входящую ссылку. / Adds an incoming link."""
        self.incoming_links.add(source)

    def total_connections(self) -> int:
        """Общее количество связей. / Total number of connections."""
        return len(self.incoming_links) + len(self.outgoing_links)

    def calculate_checksum(self, content: str) -> str:
        """
        Вычисляет MD5-контрольную сумму содержимого.
        Computes an MD5 checksum of the file content.
        """
        return hashlib.md5(content.encode('utf-8')).hexdigest()

    def __repr__(self):
        return f"Node({self.name}, in={len(self.incoming_links)}, out={len(self.outgoing_links)})"


# ═════════════════════════════════════════════════════════════════
# BacklinkDatabase — база данных / database
# ═════════════════════════════════════════════════════════════════

class BacklinkDatabase:
    """
    База данных обратных ссылок с аналитикой и кэшированием.
    Backlink database with analytics and file-level caching.
    """

    def __init__(self, root_directory: str = None):
        # ── Корневая директория / Root directory ───────────────────
        self.root_directory = root_directory
        self.nodes:      Dict[str, BacklinkNode] = {}
        self.last_scan   = None
        self.scan_stats  = {}

        # ── Кэш и индексы / Cache and indices ─────────────────────
        self._cache_file:   Optional[str]              = None
        self._broken_links: Set[Tuple[str, str]]        = set()
        self._tag_index:    Dict[str, Set[str]]         = defaultdict(set)
        self._alias_index:  Dict[str, str]              = {}

    # ─────────────────────────────────────────────────────────────
    # Сканирование / Scanning
    # ─────────────────────────────────────────────────────────────

    def scan_directory(self, directory: str = None, only_file: str = None, use_cache: bool = True):
        """
        Сканирует директорию с поддержкой кэширования и инкрементальных обновлений.
        Scans the directory with caching support and incremental updates.
        """
        if directory:
            self.root_directory = directory
            self._cache_file    = os.path.join(directory, '.obsidian', 'backlinks_cache.json')

        if not self.root_directory or not os.path.exists(self.root_directory):
            return

        start_time = datetime.now()

        if only_file:
            # ── Инкрементальное обновление одного файла / Single-file incremental update
            self._incremental_update(only_file)
        else:
            # ── Полное сканирование с опциональным кэшем / Full scan with optional cache
            if use_cache and self._load_cache():
                print("✓ Кэш загружен успешно / Cache loaded successfully")
            else:
                self._full_scan()
                self._save_cache()

        self._build_backlinks()
        self._build_indices()
        self._calculate_metrics()

        scan_duration = (datetime.now() - start_time).total_seconds()
        self.last_scan  = datetime.now()
        self.scan_stats = {
            'duration':        scan_duration,
            'files_processed': len(self.nodes),
            'timestamp':       self.last_scan,
        }

    def _full_scan(self):
        """
        Полное сканирование всех .md-файлов в дереве директорий.
        Full recursive scan of all .md files in the directory tree.
        """
        self.nodes.clear()
        file_count = 0

        for root, dirs, files in os.walk(self.root_directory):
            # Исключаем скрытые папки / Skip hidden directories
            dirs[:] = [d for d in dirs if not d.startswith('.')]

            for file in files:
                if file.endswith('.md'):
                    file_path = os.path.join(root, file)
                    self._process_file(file_path)
                    file_count += 1

        print(f"✓ Отсканировано файлов / Files scanned: {file_count}")

    def _incremental_update(self, file_path: str):
        """
        Инкрементальное обновление одного файла без полного пересканирования.
        Incremental update for a single file without a full rescan.
        """
        if not os.path.exists(file_path) or not file_path.endswith('.md'):
            return

        # Удаляем старую версию из индексов / Remove stale entry from indices
        file_name = os.path.splitext(os.path.basename(file_path))[0]
        if file_name in self.nodes:
            old_node = self.nodes[file_name]
            self._remove_from_indices(old_node)

        # Обрабатываем заново / Re-process the file
        self._process_file(file_path)

    def _process_file(self, file_path: str):
        """
        Обрабатывает файл с извлечением всех метаданных, ссылок и тегов.
        Processes a file, extracting metadata, links, tags, and statistics.
        """
        node = BacklinkNode(file_path)

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # ── Системные метаданные файла / File system metadata ──
            stat               = os.stat(file_path)
            node.file_size     = stat.st_size
            node.modified_date = datetime.fromtimestamp(stat.st_mtime)
            node.checksum      = node.calculate_checksum(content)

            # ── Подсчёт слов (без YAML и кодовых блоков) / Word count (excl. YAML and code)
            clean_content  = re.sub(r'^---\s*\n.*?\n---', '', content, flags=re.DOTALL)
            clean_content  = re.sub(r'```.*?```', '', clean_content, flags=re.DOTALL)
            node.word_count = len(re.findall(r'\b\w+\b', clean_content))

            # ── Извлечение структурированных данных / Extract structured data
            self._extract_yaml(content, node)
            self._extract_links(content, node)
            self._extract_tags(content, node)
            self._extract_headers(content, node)

            # ── Подсчёт специальных элементов / Count special elements
            node.code_blocks = len(re.findall(r'```', content)) // 2
            node.images      = len(re.findall(r'!\[.*?\]\(.*?\)', content))

        except Exception as e:
            print(f"⚠ Ошибка обработки / Processing error — {file_path}: {e}")

        self.nodes[node.name] = node

    # ─────────────────────────────────────────────────────────────
    # Извлечение данных / Data extraction
    # ─────────────────────────────────────────────────────────────

    def _extract_yaml(self, content: str, node: BacklinkNode):
        """
        Извлекает YAML front matter и парсит ключевые поля.
        Extracts YAML front matter and parses key fields.
        """
        yaml_match = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
        if not yaml_match:
            return

        yaml_content = yaml_match.group(1)

        # ── Простой парсинг ключей / Simple key-value parsing ─────
        for line in yaml_content.split('\n'):
            if ':' in line:
                key, value          = line.split(':', 1)
                node.yaml_metadata[key.strip()] = value.strip()

        # ── Алиасы / Aliases ──────────────────────────────────────
        alias_match = re.search(r'aliases?:\s*\[(.*?)\]', yaml_content)
        if alias_match:
            node.aliases = set(
                a.strip().strip('"\'') for a in alias_match.group(1).split(',')
            )

        # ── Теги из YAML / YAML tags ──────────────────────────────
        tags_match = re.search(r'tags?:\s*(?:\[(.*?)\]|(.*))', yaml_content)
        if tags_match:
            tags_str = tags_match.group(1) or tags_match.group(2)
            if tags_str:
                yaml_tags = [t.strip().strip('"\'#') for t in tags_str.split(',') if t.strip()]
                node.tags.update(yaml_tags)

        # ── Дата создания / Created date ───────────────────────────
        created_match = re.search(r'created?:\s*(.+)', yaml_content)
        if created_match:
            try:
                node.created_date = datetime.fromisoformat(created_match.group(1).strip())
            except ValueError:
                pass

    def _extract_links(self, content: str, node: BacklinkNode):
        """
        Извлекает все типы ссылок: wiki-ссылки и Markdown-ссылки на .md.
        Extracts all link types: wiki-links and Markdown links to .md files.
        """
        # ── Wiki-ссылки [[...]] ────────────────────────────────────
        for link in re.findall(r'\[\[([^\]]+)\]\]', content):
            # Поддержка [[link|alias]] и [[link#section]]
            # Support for [[link|alias]] and [[link#section]]
            link = link.split('|')[0].split('#')[0].strip()
            if link:
                node.add_outgoing(link)

        # ── Markdown-ссылки [text](file.md) ───────────────────────
        for text, link in re.findall(r'\[([^\]]+)\]\(([^)]+\.md)\)', content):
            link_name = os.path.splitext(os.path.basename(link))[0]
            node.add_outgoing(link_name)

    def _extract_tags(self, content: str, node: BacklinkNode):
        """
        Извлекает инлайн-теги #tag, исключая HEX-цвета (#fff, #aabbcc).
        Extracts inline #tags while excluding HEX color codes.
        """
        hex_color_pattern = r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b'

        # Паттерн тегов Obsidian — начинается с # вне HEX
        # Obsidian tag pattern — starts with # outside of HEX context
        tag_pattern = (
            r'(?:^|\s)#(?!\d*[0-9a-fA-F]{6}\b)(?!\d*[0-9a-fA-F]{3}\b)'
            r'([a-zA-Z0-9_/-]+)(?!\w)'
        )

        # Удаляем HEX-цвета перед поиском тегов для надёжности
        # Remove HEX colors before tag search as an extra guard
        content_clean = re.sub(hex_color_pattern, ' HEX-COLOR-PLACEHOLDER ', content)

        for tag in re.findall(tag_pattern, content_clean, re.MULTILINE):
            # Дополнительная проверка HEX-формата / Extra HEX format check
            if re.match(r'^[0-9a-fA-F]{6}$', tag) or re.match(r'^[0-9a-fA-F]{3}$', tag):
                continue
            if len(tag) in (3, 6) and all(c in '0123456789abcdefABCDEF' for c in tag):
                continue
            node.tags.add(tag)

    def _extract_headers(self, content: str, node: BacklinkNode):
        """
        Извлекает все заголовки Markdown (# ## ### ...).
        Extracts all Markdown headings.
        """
        node.headers = [
            h.strip()
            for h in re.findall(r'^#+\s+(.+)$', content, re.MULTILINE)
        ]

    # ─────────────────────────────────────────────────────────────
    # Построение графа / Graph construction
    # ─────────────────────────────────────────────────────────────

    def _build_backlinks(self):
        """
        Строит обратные ссылки и собирает битые (ссылки на несуществующие файлы).
        Builds incoming links and collects broken links (targets not in the graph).
        """
        # Сброс предыдущего состояния / Reset previous state
        for node in self.nodes.values():
            node.incoming_links.clear()
        self._broken_links.clear()

        for node_name, node in self.nodes.items():
            for target in node.outgoing_links:
                if target in self.nodes:
                    # Прямое попадание / Direct match
                    self.nodes[target].add_incoming(node_name)
                else:
                    # Поиск через алиасы / Try alias resolution
                    resolved = self._resolve_alias(target)
                    if resolved:
                        self.nodes[resolved].add_incoming(node_name)
                    else:
                        self._broken_links.add((node_name, target))

    def _build_indices(self):
        """
        Строит индексы тегов и алиасов для быстрого поиска.
        Builds tag and alias indices for fast lookup.
        """
        self._tag_index.clear()
        self._alias_index.clear()

        for name, node in self.nodes.items():
            # ── Индекс тегов / Tag index ───────────────────────────
            for tag in node.tags:
                self._tag_index[tag.lower()].add(name)

            # ── Индекс алиасов / Alias index ───────────────────────
            for alias in node.aliases:
                self._alias_index[alias.lower()] = name

    def _resolve_alias(self, link: str) -> Optional[str]:
        """
        Разрешает алиас в имя файла. Возвращает None если не найдено.
        Resolves an alias to a file name. Returns None if not found.
        """
        return self._alias_index.get(link.lower())

    # ─────────────────────────────────────────────────────────────
    # Граф-метрики / Graph metrics
    # ─────────────────────────────────────────────────────────────

    def _calculate_metrics(self):
        """
        Вычисляет degree centrality и PageRank для всех узлов.
        Computes degree centrality and PageRank for all nodes.
        """
        if not self.nodes:
            return

        total_nodes = len(self.nodes)

        # ── Degree Centrality ──────────────────────────────────────
        for node in self.nodes.values():
            node.degree_centrality = (
                node.total_connections() / (total_nodes - 1)
                if total_nodes > 1 else 0
            )

        # ── PageRank (упрощённый) / Simplified PageRank ────────────
        self._simple_pagerank()

    def _simple_pagerank(self, iterations: int = 10, damping: float = 0.85):
        """
        Упрощённый итеративный алгоритм PageRank.
        Simplified iterative PageRank algorithm.
        """
        N = len(self.nodes)
        if N == 0:
            return

        # Инициализация равными весами / Initialize with equal weights
        for node in self.nodes.values():
            node.pagerank = 1.0 / N

        # Итерационное уточнение / Iterative refinement
        for _ in range(iterations):
            new_ranks: Dict[str, float] = {}

            for name, node in self.nodes.items():
                rank_sum = 0.0

                # Суммируем вклад от узлов, ссылающихся на нас
                # Sum contributions from nodes that link to this one
                for incoming_name in node.incoming_links:
                    if incoming_name in self.nodes:
                        incoming_node = self.nodes[incoming_name]
                        out_degree    = len(incoming_node.outgoing_links)
                        if out_degree > 0:
                            rank_sum += incoming_node.pagerank / out_degree

                new_ranks[name] = (1 - damping) / N + damping * rank_sum

            # Применяем новые значения / Apply updated values
            for name, rank in new_ranks.items():
                self.nodes[name].pagerank = rank

    # ─────────────────────────────────────────────────────────────
    # Управление индексами / Index management
    # ─────────────────────────────────────────────────────────────

    def _remove_from_indices(self, node: BacklinkNode):
        """
        Удаляет узел из индексов тегов и алиасов (перед обновлением).
        Removes a node from tag and alias indices (before re-processing).
        """
        for tag in node.tags:
            self._tag_index[tag.lower()].discard(node.name)

        for alias in node.aliases:
            self._alias_index.pop(alias.lower(), None)

    # ─────────────────────────────────────────────────────────────
    # Кэширование / Cache I/O
    # ─────────────────────────────────────────────────────────────

    def _load_cache(self) -> bool:
        """
        Загружает граф из файла кэша. Возвращает False при ошибке или несовпадении версии.
        Loads the graph from the cache file. Returns False on error or version mismatch.
        """
        if not self._cache_file or not os.path.exists(self._cache_file):
            return False

        try:
            with open(self._cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)

            # Проверка версии формата / Format version check
            if cache_data.get('version') != '2.0':
                return False

            # Восстановление узлов / Restore nodes
            for node_data in cache_data.get('nodes', []):
                node = BacklinkNode(node_data['file_path'])
                node.__dict__.update(node_data)
                node.outgoing_links = set(node_data['outgoing_links'])
                node.incoming_links = set(node_data['incoming_links'])
                node.tags           = set(node_data['tags'])
                node.aliases        = set(node_data['aliases'])
                self.nodes[node.name] = node

            return True

        except Exception as e:
            print(f"⚠ Ошибка загрузки кэша / Cache load error: {e}")
            return False

    def _save_cache(self):
        """
        Сохраняет граф в файл кэша (формат JSON v2.0).
        Saves the graph to the cache file (JSON format v2.0).
        """
        if not self._cache_file:
            return

        os.makedirs(os.path.dirname(self._cache_file), exist_ok=True)

        try:
            cache_data: Dict = {
                'version':   '2.0',
                'timestamp': datetime.now().isoformat(),
                'nodes':     [],
            }

            for node in self.nodes.values():
                node_data = node.__dict__.copy()

                # Сериализация множеств и дат / Serialize sets and dates
                node_data['outgoing_links'] = list(node.outgoing_links)
                node_data['incoming_links'] = list(node.incoming_links)
                node_data['tags']           = list(node.tags)
                node_data['aliases']        = list(node.aliases)

                if node.created_date:
                    node_data['created_date']  = node.created_date.isoformat()
                if node.modified_date:
                    node_data['modified_date'] = node.modified_date.isoformat()

                cache_data['nodes'].append(node_data)

            with open(self._cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"⚠ Ошибка сохранения кэша / Cache save error: {e}")

    # ─────────────────────────────────────────────────────────────
    # Публичные методы / Public API
    # ─────────────────────────────────────────────────────────────

    def get_backlinks(self, file_name: str) -> List[str]:
        """Возвращает отсортированный список входящих ссылок. / Returns sorted incoming links."""
        name = os.path.splitext(os.path.basename(file_name))[0]
        return sorted(self.nodes[name].incoming_links) if name in self.nodes else []

    def get_outgoing_links(self, file_name: str) -> List[str]:
        """Возвращает отсортированный список исходящих ссылок. / Returns sorted outgoing links."""
        name = os.path.splitext(os.path.basename(file_name))[0]
        return sorted(self.nodes[name].outgoing_links) if name in self.nodes else []

    def get_broken_links(self) -> List[Tuple[str, str]]:
        """Возвращает список битых ссылок. / Returns the list of broken links."""
        return sorted(self._broken_links)

    def get_orphans(self) -> List[str]:
        """Возвращает файлы без единой связи. / Returns files with no connections."""
        return sorted(name for name, node in self.nodes.items() if node.total_connections() == 0)

    def get_hubs(self, min_connections: int = 5) -> List[Tuple[str, int]]:
        """
        Возвращает файлы-хабы с числом связей ≥ min_connections.
        Returns hub files with connection count ≥ min_connections.
        """
        hubs = [
            (name, node.total_connections())
            for name, node in self.nodes.items()
            if node.total_connections() >= min_connections
        ]
        return sorted(hubs, key=lambda x: x[1], reverse=True)

    def get_top_pagerank(self, limit: int = 10) -> List[Tuple[str, float]]:
        """
        Возвращает топ-N файлов по PageRank.
        Returns the top-N files by PageRank score.
        """
        ranked = [(name, node.pagerank) for name, node in self.nodes.items()]
        return sorted(ranked, key=lambda x: x[1], reverse=True)[:limit]

    def find_by_tag(self, tag: str) -> List[str]:
        """Поиск файлов по тегу. / Finds files by tag name."""
        return sorted(self._tag_index.get(tag.lower(), set()))

    def search_content(self, query: str) -> List[Tuple[str, int]]:
        """
        Умный поиск по имени файла, алиасам, тегам и заголовкам.
        Smart search across file name, aliases, tags, and headings.
        Результаты отсортированы по убыванию релевантности. / Results sorted by relevance desc.
        """
        query_lower = query.lower()
        results     = []

        for name, node in self.nodes.items():
            score = 0

            # ── Совпадение в имени файла (высший приоритет) / Name match (highest priority)
            if query_lower in name.lower():
                score += 10

            # ── Совпадение в алиасах / Alias match ─────────────────
            for alias in node.aliases:
                if query_lower in alias.lower():
                    score += 5

            # ── Совпадение в тегах / Tag match ─────────────────────
            for tag in node.tags:
                if query_lower in tag.lower():
                    score += 3

            # ── Совпадение в заголовках / Heading match ─────────────
            for header in node.headers:
                if query_lower in header.lower():
                    score += 2

            if score > 0:
                results.append((name, score))

        return sorted(results, key=lambda x: x[1], reverse=True)

    def get_stats(self) -> Dict:
        """
        Возвращает расширенную статистику по базе.
        Returns extended statistics for the knowledge base.
        """
        if not self.nodes:
            return {}

        total_files = len(self.nodes)
        total_links = sum(len(n.outgoing_links) for n in self.nodes.values())
        total_tags  = len(self._tag_index)
        total_words = sum(n.word_count for n in self.nodes.values())

        return {
            'total_files':        total_files,
            'total_links':        total_links,
            'total_tags':         total_tags,
            'total_words':        total_words,
            'broken_links':       len(self._broken_links),
            'orphans':            len(self.get_orphans()),
            'average_connections': total_links / total_files if total_files > 0 else 0,
            'average_words':      total_words / total_files if total_files > 0 else 0,
            'last_scan':          self.last_scan,
            'scan_duration':      self.scan_stats.get('duration', 0),
        }

    # ─────────────────────────────────────────────────────────────
    # Экспорт графа / Graph export
    # ─────────────────────────────────────────────────────────────

    def export_graph_data(self, format: str = 'vis') -> Dict:
        """
        Экспортирует граф в один из поддерживаемых форматов: vis | d3 | cytoscape.
        Exports the graph in one of: vis | d3 | cytoscape format.
        """
        if format == 'vis':
            return self._export_vis_format()
        elif format == 'd3':
            return self._export_d3_format()
        else:
            return self._export_cytoscape_format()

    def _export_vis_format(self) -> Dict:
        """Экспорт для vis.js. / Export for vis.js."""
        nodes_data: List[Dict] = []
        edges_data: List[Dict] = []

        for name, node in self.nodes.items():
            # Размер узла пропорционален числу связей / Node size scales with connections
            size  = 10 + node.total_connections() * 2
            color = self._get_node_color(node)

            nodes_data.append({
                'id':       name,
                'label':    name,
                'title':    self._get_node_tooltip(node),
                'size':     size,
                'color':    color,
                'pagerank': node.pagerank,
            })

            for target in node.outgoing_links:
                if target in self.nodes:
                    edges_data.append({'from': name, 'to': target, 'arrows': 'to'})

        return {'nodes': nodes_data, 'edges': edges_data, 'stats': self.get_stats()}

    def _export_d3_format(self) -> Dict:
        """Экспорт для D3.js. / Export for D3.js."""
        nodes = [{'id': name, 'group': 1} for name in self.nodes]
        links = [
            {'source': name, 'target': target, 'value': 1}
            for name, node in self.nodes.items()
            for target in node.outgoing_links
            if target in self.nodes
        ]
        return {'nodes': nodes, 'links': links}

    def _export_cytoscape_format(self) -> Dict:
        """Экспорт для Cytoscape.js. / Export for Cytoscape.js."""
        elements: List[Dict] = []

        for name, node in self.nodes.items():
            elements.append({'data': {'id': name, 'label': name, 'pagerank': node.pagerank}})

        for name, node in self.nodes.items():
            for target in node.outgoing_links:
                if target in self.nodes:
                    elements.append({'data': {'source': name, 'target': target}})

        return {'elements': elements}

    # ─────────────────────────────────────────────────────────────
    # Вспомогательные методы визуализации / Visualization helpers
    # ─────────────────────────────────────────────────────────────

    def _get_node_color(self, node: BacklinkNode) -> str:
        """
        Определяет цвет узла по его роли и текущей теме графа.
        """
        gc = _get_bl_theme(self.current_theme if hasattr(self, 'current_theme') else 'dark')['graph']
        if node.total_connections() == 0:
            return gc['orphan']
        if node.total_connections() >= 5:
            return gc['hub']
        if node.pagerank > 0.05:
            return gc['high_pr']
        return gc['default']

    def _get_node_tooltip(self, node: BacklinkNode) -> str:
        """
        Генерирует HTML-подсказку для узла графа.
        Generates an HTML tooltip for a graph node.
        """
        parts = [
            f"<b>{node.name}</b>",
            f"Связей: {node.total_connections()}",
            f"Слов: {node.word_count}",
            f"PageRank: {node.pagerank:.4f}",
        ]
        if node.tags:
            parts.append(f"Теги: {', '.join(list(node.tags)[:3])}")
        return "<br>".join(parts)


# ═════════════════════════════════════════════════════════════════
# Палитры тем для BacklinkPanel
# Каждая тема содержит:
#   qss    — стили виджетов диалога
#   graph  — цвета vis.js-графа
#   yaml   — цвета типов в YAML-вкладке
# ═════════════════════════════════════════════════════════════════

BACKLINK_THEMES: Dict[str, Dict] = {
    'dark': {
        'qss': """
            QDialog,QWidget{background:#1e1e1e;color:#d4d4d4;}
            QTabWidget::pane{border:1px solid #333;}
            QTabBar::tab{background:#2d2d2d;color:#969696;padding:6px 12px;}
            QTabBar::tab:selected{background:#1e1e1e;color:#e0e0e0;border-bottom:2px solid #007acc;}
            QTabBar::tab:hover{background:#3e3e42;}
            QTreeWidget,QListWidget,QTableWidget{background:#252526;color:#d4d4d4;border:none;alternate-background-color:#2a2a2a;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#094771;color:#fff;}
            QTreeWidget::item:hover,QListWidget::item:hover{background:#2a2d2e;}
            QHeaderView::section{background:#2d2d2d;color:#d4d4d4;border:1px solid #3c3c3c;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#3c3c3c;color:#d4d4d4;border:1px solid #555;border-radius:3px;padding:2px 5px;}
            QLineEdit:focus,QComboBox:focus{border-color:#007acc;}
            QPushButton{background:#3c3c3c;color:#d4d4d4;border:1px solid #555;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#505050;border-color:#007acc;}
            QPushButton:checked{background:#094771;border-color:#007acc;}
            QGroupBox{border:1px solid #444;border-radius:5px;margin-top:8px;color:#aaa;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#333;}
            QScrollBar:vertical{background:#1a1a1a;width:8px;}
            QScrollBar::handle:vertical{background:#424242;border-radius:4px;min-height:20px;}
            QCheckBox{color:#d4d4d4;} QLabel{color:#d4d4d4;}
            QTextBrowser{background:#252526;color:#d4d4d4;border:none;}
        """,
        'graph': {
            'bg': '#1a1a1a', 'text': '#ffffff',
            'node_font': '#ffffff', 'node_stroke': '#1a1a1a',
            'default': '#74b9ff', 'hub': '#4ecdc4',
            'orphan': '#888888', 'high_pr': '#ff6b6b',
            'edge': 'rgba(255,255,255,0.25)',
            'panel_bg': 'rgba(30,30,30,0.92)', 'panel_text': '#e0e0e0',
            'panel_border': '#444',
        },
        'yaml': {
            'key': '#56b6c2', 'section': '#7aa8d4', 'muted': '#888',
            'bool_bg': '#1a3320', 'null_bg': '#332e1a',
            'num_bg':  '#1a2a3a', 'array_bg': '#2a1a3a',
        },
    },
    'light': {
        'qss': """
            QDialog,QWidget{background:#f0f0f0;color:#1a1a1a;}
            QTabWidget::pane{border:1px solid #ccc;}
            QTabBar::tab{background:#e0e0e0;color:#555;padding:6px 12px;}
            QTabBar::tab:selected{background:#fff;color:#000;border-bottom:2px solid #0078d4;}
            QTabBar::tab:hover{background:#d0d0d0;}
            QTreeWidget,QListWidget,QTableWidget{background:#fff;color:#1a1a1a;border:none;alternate-background-color:#f8f8f8;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#cce5ff;color:#003d82;}
            QTreeWidget::item:hover,QListWidget::item:hover{background:#e5f0ff;}
            QHeaderView::section{background:#ececec;color:#333;border:1px solid #ddd;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#fff;color:#1a1a1a;border:1px solid #bbb;border-radius:3px;padding:2px 5px;}
            QLineEdit:focus,QComboBox:focus{border-color:#0078d4;}
            QPushButton{background:#e8e8e8;color:#333;border:1px solid #ccc;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#d8d8d8;border-color:#0078d4;}
            QPushButton:checked{background:#cce5ff;border-color:#0078d4;}
            QGroupBox{border:1px solid #ccc;border-radius:5px;margin-top:8px;color:#666;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#d0d0d0;}
            QScrollBar:vertical{background:#ececec;width:8px;}
            QScrollBar::handle:vertical{background:#c1c1c1;border-radius:4px;min-height:20px;}
            QCheckBox{color:#1a1a1a;} QLabel{color:#1a1a1a;}
            QTextBrowser{background:#fff;color:#1a1a1a;border:none;}
        """,
        'graph': {
            'bg': '#f5f5f5', 'text': '#333333',
            'node_font': '#222222', 'node_stroke': '#ffffff',
            'default': '#2980b9', 'hub': '#16a085',
            'orphan': '#95a5a6', 'high_pr': '#e74c3c',
            'edge': 'rgba(0,0,0,0.2)',
            'panel_bg': 'rgba(255,255,255,0.95)', 'panel_text': '#333',
            'panel_border': '#ddd',
        },
        'yaml': {
            'key': '#0066cc', 'section': '#2563eb', 'muted': '#999',
            'bool_bg': '#dcfce7', 'null_bg': '#fef9c3',
            'num_bg':  '#dbeafe', 'array_bg': '#f3e8ff',
        },
    },
    'blue': {
        'qss': """
            QDialog,QWidget{background:#e6f3ff;color:#003366;}
            QTabBar::tab{background:#c8e4ff;color:#004080;padding:6px 12px;}
            QTabBar::tab:selected{background:#fff;color:#003366;border-bottom:2px solid #0056b3;}
            QTreeWidget,QListWidget,QTableWidget{background:#f0f8ff;color:#003366;border:none;alternate-background-color:#e6f3ff;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#add6ff;color:#003366;}
            QHeaderView::section{background:#c8e4ff;color:#003366;border:1px solid #add6ff;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#fff;color:#003366;border:1px solid #add6ff;border-radius:3px;padding:2px 5px;}
            QPushButton{background:#e6f3ff;color:#0056b3;border:1px solid #add6ff;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#c8e4ff;} QPushButton:checked{background:#add6ff;}
            QGroupBox{border:1px solid #add6ff;border-radius:5px;margin-top:8px;color:#0056b3;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#add6ff;}
            QScrollBar:vertical{background:#d0ecff;width:8px;}
            QScrollBar::handle:vertical{background:#7ab8e8;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#f0f8ff;color:#003366;border:none;}
        """,
        'graph': {
            'bg': '#dbeeff', 'text': '#003366',
            'node_font': '#003366', 'node_stroke': '#dbeeff',
            'default': '#0066cc', 'hub': '#0099aa',
            'orphan': '#8899aa', 'high_pr': '#cc3300',
            'edge': 'rgba(0,86,179,0.3)',
            'panel_bg': 'rgba(230,243,255,0.95)', 'panel_text': '#003366',
            'panel_border': '#add6ff',
        },
        'yaml': {
            'key': '#0056b3', 'section': '#0077cc', 'muted': '#6699bb',
            'bool_bg': '#d1fae5', 'null_bg': '#fef3c7',
            'num_bg':  '#bfdbfe', 'array_bg': '#e9d5ff',
        },
    },
    'green': {
        'qss': """
            QDialog,QWidget{background:#f0fff0;color:#006400;}
            QTabBar::tab{background:#c8f0c8;color:#006400;padding:6px 12px;}
            QTabBar::tab:selected{background:#fff;color:#006400;border-bottom:2px solid #228b22;}
            QTreeWidget,QListWidget,QTableWidget{background:#f5fff5;color:#006400;border:none;alternate-background-color:#eeffee;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#90ee90;color:#003300;}
            QHeaderView::section{background:#c8f0c8;color:#006400;border:1px solid #90ee90;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#fff;color:#006400;border:1px solid #90ee90;border-radius:3px;padding:2px 5px;}
            QPushButton{background:#f0fff0;color:#228b22;border:1px solid #90ee90;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#d0f0d0;} QPushButton:checked{background:#90ee90;}
            QGroupBox{border:1px solid #90ee90;border-radius:5px;margin-top:8px;color:#228b22;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#90ee90;}
            QScrollBar:vertical{background:#d0f0d0;width:8px;}
            QScrollBar::handle:vertical{background:#80c080;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#f5fff5;color:#006400;border:none;}
        """,
        'graph': {
            'bg': '#e6ffe6', 'text': '#006400',
            'node_font': '#003300', 'node_stroke': '#e6ffe6',
            'default': '#228b22', 'hub': '#008b8b',
            'orphan': '#778877', 'high_pr': '#cc4400',
            'edge': 'rgba(34,139,34,0.35)',
            'panel_bg': 'rgba(240,255,240,0.95)', 'panel_text': '#006400',
            'panel_border': '#90ee90',
        },
        'yaml': {
            'key': '#226622', 'section': '#2e8b2e', 'muted': '#669966',
            'bool_bg': '#d1fae5', 'null_bg': '#fef9c3',
            'num_bg':  '#dbeafe', 'array_bg': '#f3e8ff',
        },
    },
    'high_contrast': {
        'qss': """
            QDialog,QWidget{background:#000;color:#fff;}
            QTabBar::tab{background:#111;color:#fff;padding:6px 12px;border:1px solid #f2cc60;}
            QTabBar::tab:selected{background:#000;color:#f2cc60;border-bottom:3px solid #f2cc60;}
            QTreeWidget,QListWidget,QTableWidget{background:#000;color:#fff;border:1px solid #f2cc60;alternate-background-color:#111;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#f2cc60;color:#000;}
            QHeaderView::section{background:#000;color:#f2cc60;border:1px solid #f2cc60;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#000;color:#fff;border:1px solid #f2cc60;border-radius:0;padding:2px 5px;}
            QPushButton{background:#000;color:#fff;border:1px solid #f2cc60;border-radius:0;padding:4px 10px;}
            QPushButton:hover{background:#222;color:#f2cc60;}
            QPushButton:checked{background:#333;color:#f2cc60;}
            QGroupBox{border:1px solid #f2cc60;border-radius:0;margin-top:8px;color:#f2cc60;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#f2cc60;}
            QScrollBar:vertical{background:#000;width:10px;border:1px solid #f2cc60;}
            QScrollBar::handle:vertical{background:#f2cc60;min-height:20px;}
            QCheckBox{color:#fff;} QLabel{color:#fff;}
            QTextBrowser{background:#000;color:#fff;border:1px solid #f2cc60;}
        """,
        'graph': {
            'bg': '#000000', 'text': '#ffffff',
            'node_font': '#ffff00', 'node_stroke': '#000000',
            'default': '#f2cc60', 'hub': '#00ffff',
            'orphan': '#888888', 'high_pr': '#ff4444',
            'edge': 'rgba(242,204,96,0.6)',
            'panel_bg': 'rgba(0,0,0,0.95)', 'panel_text': '#ffff00',
            'panel_border': '#f2cc60',
        },
        'yaml': {
            'key': '#ffff00', 'section': '#00ffff', 'muted': '#aaa',
            'bool_bg': '#003300', 'null_bg': '#333300',
            'num_bg':  '#000033', 'array_bg': '#330033',
        },
    },
    'absolute_white': {
        'qss': """
            QDialog,QWidget{background:#fff;color:#000;}
            QTabBar::tab{background:#fdfdfd;color:#000;padding:6px 12px;border:1px solid #eee;}
            QTabBar::tab:selected{background:#fff;color:#000;border-bottom:2px solid #000;}
            QTreeWidget,QListWidget,QTableWidget{background:#fff;color:#000;border:1px solid #eee;alternate-background-color:#fafafa;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#e0e0e0;color:#000;}
            QHeaderView::section{background:#f5f5f5;color:#000;border:1px solid #ddd;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#fff;color:#000;border:1px solid #ccc;border-radius:3px;padding:2px 5px;}
            QPushButton{background:#f5f5f5;color:#000;border:1px solid #ccc;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#e8e8e8;border-color:#000;}
            QPushButton:checked{background:#e0e0e0;border-color:#000;}
            QGroupBox{border:1px solid #ccc;border-radius:3px;margin-top:8px;color:#444;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#e0e0e0;}
            QScrollBar:vertical{background:#f5f5f5;width:8px;}
            QScrollBar::handle:vertical{background:#c0c0c0;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#fff;color:#000;border:none;}
        """,
        'graph': {
            'bg': '#ffffff', 'text': '#000000',
            'node_font': '#000000', 'node_stroke': '#ffffff',
            'default': '#1a6db5', 'hub': '#116644',
            'orphan': '#999999', 'high_pr': '#cc2200',
            'edge': 'rgba(0,0,0,0.25)',
            'panel_bg': 'rgba(255,255,255,0.97)', 'panel_text': '#000',
            'panel_border': '#ccc',
        },
        'yaml': {
            'key': '#cc0000', 'section': '#333333', 'muted': '#999',
            'bool_bg': '#d1fae5', 'null_bg': '#fef9c3',
            'num_bg':  '#dbeafe', 'array_bg': '#f3e8ff',
        },
    },
    'absolute_black': {
        'qss': """
            QDialog,QWidget{background:#000;color:#fff;}
            QTabBar::tab{background:#111;color:#888;padding:6px 12px;}
            QTabBar::tab:selected{background:#000;color:#fff;border-bottom:2px solid #fff;}
            QTreeWidget,QListWidget,QTableWidget{background:#000;color:#fff;border:1px solid #333;alternate-background-color:#0a0a0a;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#333;color:#fff;}
            QHeaderView::section{background:#111;color:#aaa;border:1px solid #333;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#000;color:#fff;border:1px solid #333;border-radius:3px;padding:2px 5px;}
            QPushButton{background:#111;color:#fff;border:1px solid #333;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#222;border-color:#fff;}
            QGroupBox{border:1px solid #333;border-radius:4px;margin-top:8px;color:#aaa;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#222;}
            QScrollBar:vertical{background:#0a0a0a;width:8px;}
            QScrollBar::handle:vertical{background:#333;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#000;color:#fff;border:none;}
        """,
        'graph': {
            'bg': '#000000', 'text': '#ffffff',
            'node_font': '#ffffff', 'node_stroke': '#000000',
            'default': '#4fc3f7', 'hub': '#4ec9a9',
            'orphan': '#666666', 'high_pr': '#ff8a65',
            'edge': 'rgba(255,255,255,0.2)',
            'panel_bg': 'rgba(10,10,10,0.95)', 'panel_text': '#ddd',
            'panel_border': '#333',
        },
        'yaml': {
            'key': '#ff8a65', 'section': '#81d4fa', 'muted': '#666',
            'bool_bg': '#1a3320', 'null_bg': '#2a2a00',
            'num_bg':  '#0a1a2a', 'array_bg': '#1a0a2a',
        },
    },
    'github_light': {
        'qss': """
            QDialog,QWidget{background:#fff;color:#1f2328;font-family:'Segoe UI',sans-serif;}
            QTabBar::tab{background:#f6f8fa;color:#57606a;padding:6px 12px;border:1px solid #d0d7de;}
            QTabBar::tab:selected{background:#fff;color:#1f2328;border-bottom:2px solid #fd8c73;}
            QTreeWidget,QListWidget,QTableWidget{background:#fff;color:#1f2328;border:1px solid #d0d7de;alternate-background-color:#f6f8fa;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#ddf4ff;color:#0969da;}
            QHeaderView::section{background:#f6f8fa;color:#57606a;border:1px solid #d0d7de;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#fff;color:#1f2328;border:1px solid #d0d7de;border-radius:6px;padding:2px 5px;}
            QLineEdit:focus{border-color:#0969da;}
            QPushButton{background:#f6f8fa;color:#24292f;border:1px solid #d0d7de;border-radius:6px;padding:4px 10px;}
            QPushButton:hover{background:#f3f4f6;}
            QPushButton:checked{background:#ddf4ff;border-color:#0969da;color:#0969da;}
            QGroupBox{border:1px solid #d0d7de;border-radius:6px;margin-top:8px;color:#57606a;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#d0d7de;}
            QScrollBar:vertical{background:#f6f8fa;width:8px;}
            QScrollBar::handle:vertical{background:#c8c8c8;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#fff;color:#1f2328;border:none;}
        """,
        'graph': {
            'bg': '#ffffff', 'text': '#1f2328',
            'node_font': '#1f2328', 'node_stroke': '#ffffff',
            'default': '#0969da', 'hub': '#1a7f37',
            'orphan': '#8c959f', 'high_pr': '#d1242f',
            'edge': 'rgba(9,105,218,0.25)',
            'panel_bg': 'rgba(246,248,250,0.97)', 'panel_text': '#1f2328',
            'panel_border': '#d0d7de',
        },
        'yaml': {
            'key': '#cf222e', 'section': '#0969da', 'muted': '#8c959f',
            'bool_bg': '#d1fae5', 'null_bg': '#fef9c3',
            'num_bg':  '#ddf4ff', 'array_bg': '#fbefff',
        },
    },
    'github_dark': {
        'qss': """
            QDialog,QWidget{background:#0d1117;color:#c9d1d9;font-family:'Segoe UI',sans-serif;}
            QTabBar::tab{background:#161b22;color:#8b949e;padding:6px 12px;border:1px solid #30363d;}
            QTabBar::tab:selected{background:#0d1117;color:#c9d1d9;border-bottom:2px solid #f78166;}
            QTreeWidget,QListWidget,QTableWidget{background:#0d1117;color:#c9d1d9;border:1px solid #30363d;alternate-background-color:#161b22;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#1f6feb;color:#fff;}
            QHeaderView::section{background:#161b22;color:#8b949e;border:1px solid #30363d;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#161b22;color:#c9d1d9;border:1px solid #30363d;border-radius:6px;padding:2px 5px;}
            QLineEdit:focus{border-color:#58a6ff;}
            QPushButton{background:#21262d;color:#c9d1d9;border:1px solid #30363d;border-radius:6px;padding:4px 10px;}
            QPushButton:hover{background:#30363d;border-color:#8b949e;}
            QPushButton:checked{background:#1f6feb;border-color:#58a6ff;color:#fff;}
            QGroupBox{border:1px solid #30363d;border-radius:6px;margin-top:8px;color:#8b949e;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#30363d;}
            QScrollBar:vertical{background:#0d1117;width:8px;}
            QScrollBar::handle:vertical{background:#30363d;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#161b22;color:#c9d1d9;border:none;}
        """,
        'graph': {
            'bg': '#0d1117', 'text': '#c9d1d9',
            'node_font': '#e6edf3', 'node_stroke': '#0d1117',
            'default': '#58a6ff', 'hub': '#3fb950',
            'orphan': '#484f58', 'high_pr': '#f85149',
            'edge': 'rgba(88,166,255,0.3)',
            'panel_bg': 'rgba(22,27,34,0.95)', 'panel_text': '#c9d1d9',
            'panel_border': '#30363d',
        },
        'yaml': {
            'key': '#ff7b72', 'section': '#58a6ff', 'muted': '#484f58',
            'bool_bg': '#112211', 'null_bg': '#252200',
            'num_bg':  '#051826', 'array_bg': '#1a0d2e',
        },
    },
    'sepia': {
        'qss': """
            QDialog,QWidget{background:#fdf6e3;color:#433422;}
            QTabBar::tab{background:#eee8d5;color:#657b83;padding:6px 12px;border:1px solid #d3c6aa;}
            QTabBar::tab:selected{background:#fdf6e3;color:#433422;border-bottom:2px solid #b58900;}
            QTreeWidget,QListWidget,QTableWidget{background:#fdf6e3;color:#433422;border:1px solid #d3c6aa;alternate-background-color:#f7f0dc;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#ded0a0;color:#2a2010;}
            QHeaderView::section{background:#eee8d5;color:#657b83;border:1px solid #d3c6aa;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#fdf6e3;color:#433422;border:1px solid #d3c6aa;border-radius:3px;padding:2px 5px;}
            QPushButton{background:#eee8d5;color:#433422;border:1px solid #d3c6aa;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#e5dcc8;border-color:#b58900;}
            QPushButton:checked{background:#ded0a0;border-color:#b58900;}
            QGroupBox{border:1px solid #d3c6aa;border-radius:4px;margin-top:8px;color:#93a1a1;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#d3c6aa;}
            QScrollBar:vertical{background:#eee8d5;width:8px;}
            QScrollBar::handle:vertical{background:#c8b88a;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#fdf6e3;color:#433422;border:none;}
        """,
        'graph': {
            'bg': '#f4ecd8', 'text': '#433422',
            'node_font': '#2a2010', 'node_stroke': '#f4ecd8',
            'default': '#268bd2', 'hub': '#b58900',
            'orphan': '#93a1a1', 'high_pr': '#dc322f',
            'edge': 'rgba(181,137,0,0.35)',
            'panel_bg': 'rgba(253,246,227,0.97)', 'panel_text': '#433422',
            'panel_border': '#d3c6aa',
        },
        'yaml': {
            'key': '#cb4b16', 'section': '#268bd2', 'muted': '#93a1a1',
            'bool_bg': '#d8f0d8', 'null_bg': '#f5f0d0',
            'num_bg':  '#d0e8f5', 'array_bg': '#ecd8f0',
        },
    },
    'nordic': {
        'qss': """
            QDialog,QWidget{background:#2e3440;color:#d8dee9;font-family:'Segoe UI',sans-serif;}
            QTabBar::tab{background:#3b4252;color:#7c8599;padding:6px 12px;border:1px solid #4c566a;}
            QTabBar::tab:selected{background:#2e3440;color:#eceff4;border-bottom:2px solid #88c0d0;}
            QTreeWidget,QListWidget,QTableWidget{background:#2e3440;color:#d8dee9;border:none;alternate-background-color:#353d4e;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#434c5e;color:#eceff4;}
            QHeaderView::section{background:#3b4252;color:#8fbcbb;border:1px solid #4c566a;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#3b4252;color:#e5e9f0;border:1px solid #4c566a;border-radius:3px;padding:2px 5px;}
            QLineEdit:focus{border-color:#88c0d0;}
            QPushButton{background:#3b4252;color:#d8dee9;border:1px solid #4c566a;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#434c5e;border-color:#88c0d0;}
            QPushButton:checked{background:#4c566a;border-color:#88c0d0;}
            QGroupBox{border:1px solid #4c566a;border-radius:4px;margin-top:8px;color:#7c8599;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#4c566a;}
            QScrollBar:vertical{background:#2e3440;width:8px;}
            QScrollBar::handle:vertical{background:#4c566a;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#3b4252;color:#d8dee9;border:none;}
        """,
        'graph': {
            'bg': '#2e3440', 'text': '#d8dee9',
            'node_font': '#eceff4', 'node_stroke': '#2e3440',
            'default': '#81a1c1', 'hub': '#88c0d0',
            'orphan': '#4c566a', 'high_pr': '#bf616a',
            'edge': 'rgba(136,192,208,0.35)',
            'panel_bg': 'rgba(59,66,82,0.95)', 'panel_text': '#d8dee9',
            'panel_border': '#4c566a',
        },
        'yaml': {
            'key': '#81a1c1', 'section': '#88c0d0', 'muted': '#4c566a',
            'bool_bg': '#1e3320', 'null_bg': '#2e2e1a',
            'num_bg':  '#1e2e3a', 'array_bg': '#2a1e3a',
        },
    },
    'pink': {
        'qss': """
            QDialog,QWidget{background:#fff0f5;color:#4a4a4a;font-family:'Segoe UI',sans-serif;}
            QTabBar::tab{background:#fce4ec;color:#880e4f;padding:6px 12px;border:1px solid #f8bbd0;}
            QTabBar::tab:selected{background:#fff;color:#ad1457;border-bottom:2px solid #f48fb1;}
            QTreeWidget,QListWidget,QTableWidget{background:#fff;color:#4a4a4a;border:1px solid #f8bbd0;alternate-background-color:#fff8fc;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#fce4ec;color:#880e4f;}
            QHeaderView::section{background:#fce4ec;color:#ad1457;border:1px solid #f8bbd0;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#fff;color:#4a4a4a;border:1px solid #f8bbd0;border-radius:3px;padding:2px 5px;}
            QLineEdit:focus{border-color:#c2185b;}
            QPushButton{background:#fce4ec;color:#c2185b;border:1px solid #f8bbd0;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#f8bbd0;} QPushButton:checked{background:#f48fb1;color:#fff;}
            QGroupBox{border:1px solid #f8bbd0;border-radius:5px;margin-top:8px;color:#ad1457;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#f8bbd0;}
            QScrollBar:vertical{background:#fff0f5;width:8px;}
            QScrollBar::handle:vertical{background:#f48fb1;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#fff;color:#4a4a4a;border:none;}
        """,
        'graph': {
            'bg': '#fff0f5', 'text': '#4a4a4a',
            'node_font': '#4a4a4a', 'node_stroke': '#fff0f5',
            'default': '#c2185b', 'hub': '#0277bd',
            'orphan': '#bdbdbd', 'high_pr': '#e53935',
            'edge': 'rgba(194,24,91,0.25)',
            'panel_bg': 'rgba(255,248,252,0.97)', 'panel_text': '#4a4a4a',
            'panel_border': '#f8bbd0',
        },
        'yaml': {
            'key': '#c2185b', 'section': '#0277bd', 'muted': '#bdbdbd',
            'bool_bg': '#d1fae5', 'null_bg': '#fef9c3',
            'num_bg':  '#dbeafe', 'array_bg': '#fce7f3',
        },
    },
    'toxic': {
        'qss': """
            QDialog,QWidget{background:#0d001a;color:#22ff00;font-family:'Consolas',monospace;}
            QTabBar::tab{background:#1a0033;color:#9d00ff;padding:6px 12px;border:1px solid #2d0059;}
            QTabBar::tab:selected{background:#0d001a;color:#22ff00;border-bottom:2px solid #22ff00;}
            QTreeWidget,QListWidget,QTableWidget{background:#0d001a;color:#22ff00;border:1px solid #2d0059;alternate-background-color:#130026;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#2d0059;color:#22ff00;}
            QHeaderView::section{background:#1a0033;color:#9d00ff;border:1px solid #2d0059;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#1a0033;color:#22ff00;border:1px solid #9d00ff;border-radius:3px;padding:2px 5px;}
            QLineEdit:focus{border-color:#22ff00;}
            QPushButton{background:#1a0033;color:#22ff00;border:1px solid #9d00ff;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#2d0059;border-color:#22ff00;}
            QPushButton:checked{background:#3d007a;border-color:#22ff00;}
            QGroupBox{border:1px solid #9d00ff;border-radius:4px;margin-top:8px;color:#9d00ff;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#2d0059;}
            QScrollBar:vertical{background:#0d001a;width:8px;border:1px solid #2d0059;}
            QScrollBar::handle:vertical{background:#3d007a;border-radius:4px;min-height:20px;}
            QCheckBox{color:#22ff00;} QLabel{color:#22ff00;}
            QTextBrowser{background:#1a0033;color:#22ff00;border:none;}
        """,
        'graph': {
            'bg': '#0d001a', 'text': '#22ff00',
            'node_font': '#22ff00', 'node_stroke': '#0d001a',
            'default': '#9d00ff', 'hub': '#22ff00',
            'orphan': '#3d007a', 'high_pr': '#ff0099',
            'edge': 'rgba(157,0,255,0.5)',
            'panel_bg': 'rgba(26,0,51,0.97)', 'panel_text': '#22ff00',
            'panel_border': '#9d00ff',
        },
        'yaml': {
            'key': '#22ff00', 'section': '#9d00ff', 'muted': '#3d007a',
            'bool_bg': '#003300', 'null_bg': '#1a1a00',
            'num_bg':  '#000033', 'array_bg': '#1a0033',
        },
    },
    'chaos': {
        'qss': """
            QDialog,QWidget{background:#3d0016;color:#00ff00;font-family:'Comic Sans MS',cursive;}
            QTabBar::tab{background:#330033;color:#00ff99;padding:6px 12px;border:1px dashed #ffcc00;}
            QTabBar::tab:selected{background:#ff5500;color:#fff;border-bottom:4px solid #fff;}
            QTreeWidget,QListWidget,QTableWidget{background:#1a3300;color:#ff9900;border:2px solid #00ffff;alternate-background-color:#220044;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#ff00ff;color:#000;}
            QHeaderView::section{background:#004d4d;color:#ff007f;border:1px solid #ff00ff;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#00004d;color:#ffff00;border:2px dashed #ff00ff;padding:2px 5px;}
            QPushButton{background:#330033;color:#00ff99;border:2px dashed #ffcc00;padding:4px 10px;}
            QPushButton:hover{background:#ff5500;color:#fff;}
            QPushButton:checked{background:#ff00ff;color:#000;}
            QGroupBox{border:2px solid #ff00ff;margin-top:8px;color:#00ffff;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#ff00ff;}
            QScrollBar:vertical{background:#00004d;width:10px;border:1px solid #ff00ff;}
            QScrollBar::handle:vertical{background:#ff00ff;min-height:20px;}
            QCheckBox{color:#00ff00;} QLabel{color:#00ff00;}
            QTextBrowser{background:#00004d;color:#ffff00;border:2px solid #ff00ff;}
        """,
        'graph': {
            'bg': '#00ff00', 'text': '#ff00ff',
            'node_font': '#000000', 'node_stroke': '#00ff00',
            'default': '#ff0000', 'hub': '#0000ff',
            'orphan': '#888800', 'high_pr': '#ff00ff',
            'edge': 'rgba(255,0,255,0.6)',
            'panel_bg': 'rgba(0,0,0,0.92)', 'panel_text': '#00ffff',
            'panel_border': '#ffff00',
        },
        'yaml': {
            'key': '#00ffff', 'section': '#ffff00', 'muted': '#888',
            'bool_bg': '#003300', 'null_bg': '#330000',
            'num_bg':  '#000033', 'array_bg': '#330033',
        },
    },
    'cosmic': {
        'qss': """
            QDialog,QWidget{background:#0a0015;color:#b0e0ff;font-family:'Courier New',monospace;}
            QTabBar::tab{background:#1a003d;color:#6ec7ff;padding:6px 12px;border:1px solid #3d0066;}
            QTabBar::tab:selected{background:#0f001a;color:#00d4ff;border-bottom:2px solid #ff6ec7;}
            QTreeWidget,QListWidget,QTableWidget{background:#0f001a;color:#b0e0ff;border:none;alternate-background-color:#130025;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#2a0052;color:#00d4ff;}
            QHeaderView::section{background:#1a003d;color:#6ec7ff;border:1px solid #3d0066;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#1a003d;color:#b0e0ff;border:1px solid #3d0066;border-radius:3px;padding:2px 5px;}
            QLineEdit:focus{border-color:#00d4ff;}
            QPushButton{background:#1a003d;color:#6ec7ff;border:1px solid #3d0066;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#2a0052;border-color:#ff6ec7;}
            QPushButton:checked{background:#2a0052;border-color:#00d4ff;color:#00d4ff;}
            QGroupBox{border:1px solid #3d0066;border-radius:4px;margin-top:8px;color:#6ec7ff;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#1a003d;}
            QScrollBar:vertical{background:#0a0015;width:8px;}
            QScrollBar::handle:vertical{background:#3d0066;border-radius:4px;min-height:20px;}
            QCheckBox{color:#b0e0ff;} QLabel{color:#b0e0ff;}
            QTextBrowser{background:#0f001a;color:#b0e0ff;border:none;}
        """,
        'graph': {
            'bg': '#0a0015', 'text': '#b0e0ff',
            'node_font': '#b0e0ff', 'node_stroke': '#0a0015',
            'default': '#00d4ff', 'hub': '#ff6ec7',
            'orphan': '#3d0066', 'high_pr': '#bd00ff',
            'edge': 'rgba(0,212,255,0.35)',
            'panel_bg': 'rgba(15,0,26,0.96)', 'panel_text': '#b0e0ff',
            'panel_border': '#3d0066',
        },
        'yaml': {
            'key': '#00d4ff', 'section': '#ff6ec7', 'muted': '#3d0066',
            'bool_bg': '#003322', 'null_bg': '#221a00',
            'num_bg':  '#001a33', 'array_bg': '#1a0033',
        },
    },
    'chaos_ultra': {
        # Базовые значения — при смене темы JS перекрашивает динамически,
        # поэтому здесь просто нейтральная тёмная база
        'qss': """
            QDialog,QWidget{background:#000;color:#fff;}
            QTabBar::tab{background:#111;color:#fff;padding:6px 12px;}
            QTabBar::tab:selected{background:#222;color:#fff;}
            QTreeWidget,QListWidget,QTableWidget{background:#000;color:#fff;border:none;alternate-background-color:#0a0a0a;}
            QTreeWidget::item:selected,QListWidget::item:selected{background:#333;}
            QHeaderView::section{background:#111;color:#aaa;border:1px solid #333;padding:3px;}
            QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#000;color:#fff;border:1px solid #555;border-radius:3px;padding:2px 5px;}
            QPushButton{background:#111;color:#fff;border:1px solid #555;border-radius:3px;padding:4px 10px;}
            QPushButton:hover{background:#333;}
            QGroupBox{border:1px solid #555;margin-top:8px;color:#aaa;padding-top:4px;}
            QGroupBox::title{subcontrol-origin:margin;left:8px;padding:0 4px;}
            QSplitter::handle{background:#333;}
            QScrollBar:vertical{background:#000;width:8px;}
            QScrollBar::handle:vertical{background:#333;border-radius:4px;min-height:20px;}
            QTextBrowser{background:#000;color:#fff;border:none;}
        """,
        'graph': {
            'bg': '#000000', 'text': '#ffffff',
            'node_font': '#ffffff', 'node_stroke': '#000000',
            'default': '#ff6600', 'hub': '#00ff00',
            'orphan': '#666666', 'high_pr': '#ff0066',
            'edge': 'rgba(255,102,0,0.5)',
            'panel_bg': 'rgba(0,0,0,0.95)', 'panel_text': '#fff',
            'panel_border': '#555',
        },
        'yaml': {
            'key': '#ff6600', 'section': '#00ffff', 'muted': '#555',
            'bool_bg': '#003300', 'null_bg': '#222200',
            'num_bg':  '#000022', 'array_bg': '#220022',
        },
    },
}

# Алиасы тем с общим базовым словарём (fallback)
_THEME_FALLBACK = 'dark'

def _get_bl_theme(theme_name: str) -> Dict:
    """Возвращает палитру для темы, с фоллбэком на dark."""
    return BACKLINK_THEMES.get(theme_name, BACKLINK_THEMES[_THEME_FALLBACK])


# ═════════════════════════════════════════════════════════════════
# BacklinkPanel — UI-панель / UI panel
# ═════════════════════════════════════════════════════════════════

class BacklinkPanel(QDialog):
    """
    Расширенная панель визуализации графа знаний с аналитикой.
    Extended knowledge-graph panel with analytics and search.
    """

    file_opened = pyqtSignal(str)

    def __init__(self, database: BacklinkDatabase, current_file: str = None, parent=None):
        super().__init__(parent)

        self.database     = database
        self.current_file = current_file
        self.current_theme: str = 'dark'   # обновляется через apply_theme()

        # ── Настройки физики графа / Graph physics settings ────────
        self.graph_settings = {
            'physics_enabled':          True,
            'physics_solver':           'forceAtlas2Based',
            'gravitational_constant':   -150,
            'central_gravity':          0.01,
            'spring_length':            150,
            'spring_constant':          0.05,
            'damping':                  0.4,
            'edge_smooth_type':         'curvedCW',
            'edge_roundness':           0.15,
            'edge_gradient':            True,
            'node_size_base':           10,
            'node_size_multiplier':     2,
            'show_arrows':              True,
            'dark_mode':                False,
            'show_labels':              True,
            'label_size':               14,
            'stabilization_iterations': 200,
        }

        self.setModal(False)
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowMinMaxButtonsHint
        )

        self.setWindowTitle("Граф знаний и аналитика")
        self.resize(1200, 800)
        self.setup_ui()
        self.apply_theme(self.current_theme)
        self.update_content()

    # ─────────────────────────────────────────────────────────────
    # Применение темы / Theme application
    # ─────────────────────────────────────────────────────────────

    def apply_theme(self, theme_name: str):
        """
        Применяет тему к панели: QSS для виджетов + цвета графа.
        Вызывается из main.py при смене темы и при инициализации.
        """
        self.current_theme = theme_name
        palette = _get_bl_theme(theme_name)

        # ── QSS на весь диалог ────────────────────────────────────
        self.setStyleSheet(palette['qss'])

        # ── dark_mode для физики-настроек (legacy) ────────────────
        dark_themes = {
            'dark', 'absolute_black', 'github_dark', 'nordic',
            'toxic', 'cosmic', 'chaos', 'chaos_ultra', 'high_contrast',
        }
        self.graph_settings['dark_mode'] = (theme_name in dark_themes)

        # ── Перерендер графа если уже построен ────────────────────
        if hasattr(self, 'graph_view') and self.database.nodes:
            self.update_graph()

        # ── Обновляем цвета YAML-вкладки если она уже загружена ───
        if hasattr(self, '_yaml_data') and self._yaml_data:
            self._yaml_populate_file_tree()
            self._yaml_populate_key_list()
            self._yaml_rebuild_table()

    # ─────────────────────────────────────────────────────────────
    # Построение UI / UI Construction
    # ─────────────────────────────────────────────────────────────

    def setup_ui(self):
        """
        Собирает основной макет окна: тулбар, сплиттер, статус-бар.
        Assembles the main window layout: toolbar, splitter, status bar.
        """
        layout = QVBoxLayout(self)

        layout.addLayout(self.create_top_bar())

        # ── Основной сплиттер: левые табы + правая панель / Main splitter: left tabs + right panel
        self.splitter = QSplitter(Qt.Orientation.Horizontal)

        self.tabs = QTabWidget()
        self.setup_tabs()
        self.splitter.addWidget(self.tabs)

        self.right_panel = QStackedWidget()
        self.setup_right_panel()
        self.splitter.addWidget(self.right_panel)

        self.splitter.setSizes([600, 600])
        layout.addWidget(self.splitter)

        layout.addLayout(self.create_bottom_bar())

    def create_top_bar(self) -> QHBoxLayout:
        """
        Создаёт верхнюю панель: кнопки обновления/вида + строка поиска.
        Creates the top toolbar: refresh/view buttons + search bar.
        """
        top_bar = QHBoxLayout()

        # ── Кнопки управления видом / View control buttons ─────────
        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_refresh.setToolTip("Пересканировать базу")
        self.btn_refresh.clicked.connect(self.refresh_database)

        self.btn_graph = QPushButton("🕸️ Граф")
        self.btn_graph.setCheckable(True)
        self.btn_graph.setToolTip("Показать интерактивный граф")
        self.btn_graph.clicked.connect(lambda: self.right_panel.setCurrentIndex(0))

        self.btn_preview = QPushButton("👁️ Превью")
        self.btn_preview.setCheckable(True)
        self.btn_preview.setToolTip("Показать предпросмотр")
        self.btn_preview.clicked.connect(lambda: self.right_panel.setCurrentIndex(1))

        # Взаимоисключающая группа кнопок / Mutually exclusive button group
        btn_group = QButtonGroup(self)
        btn_group.addButton(self.btn_graph)
        btn_group.addButton(self.btn_preview)
        self.btn_graph.setChecked(True)

        # ── Строка поиска / Search bar ─────────────────────────────
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Умный поиск (имя, тег, алиас)...")
        self.search_input.textChanged.connect(self.smart_search)

        top_bar.addWidget(self.btn_refresh)
        top_bar.addWidget(self.btn_graph)
        top_bar.addWidget(self.btn_preview)
        top_bar.addWidget(QLabel("Поиск:"))
        top_bar.addWidget(self.search_input)

        return top_bar

    def setup_tabs(self):
        """
        Добавляет все вкладки в левую панель.
        Registers all tabs in the left panel.
        """
        self.tabs.addTab(self.create_current_tab(),   "📄 Текущий")
        self.tabs.addTab(self.create_overview_tab(),  "🗺️ Обзор")
        self.tabs.addTab(self.create_tags_tab(),      "🏷️ Теги")
        self.tabs.addTab(self.create_yaml_tab(),      "📋 YAML")
        self.tabs.addTab(self.create_analytics_tab(), "📊 Аналитика")
        self.tabs.addTab(self.create_issues_tab(),    "⚠️ Проблемы")
        self.tabs.addTab(self.create_settings_tab(),  "⚙️ Настройки")

        # При переключении на YAML-вкладку — лениво загружаем
        self.tabs.currentChanged.connect(self._on_tab_switched)

    def setup_right_panel(self):
        """
        Настраивает правую панель: индекс 0 = граф, 1 = превью.
        Sets up the right panel: index 0 = graph, index 1 = preview.
        """
        # ── Граф (vis.js через WebEngine) / Graph via WebEngine ────
        self.graph_view = QWebEngineView()
        self.graph_view.setHtml(self.get_loading_html())
        self.right_panel.addWidget(self.graph_view)

        # ── Текстовое превью / Text preview ───────────────────────
        self.preview = QTextBrowser()
        self.preview.setOpenExternalLinks(False)
        self.preview.anchorClicked.connect(self.on_link_clicked)
        self.right_panel.addWidget(self.preview)

    def create_bottom_bar(self) -> QHBoxLayout:
        """
        Создаёт нижнюю панель: статус, прогресс-бар, кнопки справки и закрытия.
        Creates the bottom bar: status, progress bar, help and close buttons.
        """
        bottom_bar = QHBoxLayout()

        self.status_label   = QLabel("Готово")
        self.progress_bar   = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumWidth(200)

        bottom_bar.addWidget(self.status_label)
        bottom_bar.addWidget(self.progress_bar)
        bottom_bar.addStretch()

        btn_help  = QPushButton("❓ Справка")
        btn_close = QPushButton("Закрыть")
        btn_help.clicked.connect(self.show_help)
        btn_close.clicked.connect(self.close)

        bottom_bar.addWidget(btn_help)
        bottom_bar.addWidget(btn_close)

        return bottom_bar

    # ─────────────────────────────────────────────────────────────
    # Вкладки / Tabs
    # ─────────────────────────────────────────────────────────────

    def create_current_tab(self) -> QWidget:
        """
        Вкладка текущего файла: метаданные, входящие и исходящие ссылки.
        Current-file tab: metadata, incoming and outgoing links.
        """
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # ── Инфо-блок файла / File info block ─────────────────────
        self.current_file_info = QTextBrowser()
        self.current_file_info.setMaximumHeight(150)
        layout.addWidget(self.current_file_info)

        # ── Сплиттер входящие/исходящие / Incoming/outgoing splitter
        splitter = QSplitter(Qt.Orientation.Vertical)

        incoming_group  = QGroupBox("⬅️ Входящие ссылки (Backlinks)")
        incoming_layout = QVBoxLayout(incoming_group)
        self.backlinks_list = QListWidget()
        self.backlinks_list.itemDoubleClicked.connect(self.open_selected_file)
        self.backlinks_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.backlinks_list.customContextMenuRequested.connect(self.show_link_context_menu)
        incoming_layout.addWidget(self.backlinks_list)
        splitter.addWidget(incoming_group)

        outgoing_group  = QGroupBox("➡️ Исходящие ссылки")
        outgoing_layout = QVBoxLayout(outgoing_group)
        self.outgoing_list = QListWidget()
        self.outgoing_list.itemDoubleClicked.connect(self.open_selected_file)
        self.outgoing_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.outgoing_list.customContextMenuRequested.connect(self.show_link_context_menu)
        outgoing_layout.addWidget(self.outgoing_list)
        splitter.addWidget(outgoing_group)

        layout.addWidget(splitter)
        return widget

    def create_overview_tab(self) -> QWidget:
        """
        Вкладка обзора: таблица всех файлов с фильтрами.
        Overview tab: all-files table with filter controls.
        """
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # ── Таблица файлов / Files table ────────────────────────────
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["Файл", "↓ Вх", "↑ Исх", "Σ", "Слов", "PageRank"])
        self.tree_widget.setSortingEnabled(True)
        self.tree_widget.itemDoubleClicked.connect(self.on_tree_item_clicked)
        self.tree_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree_widget.customContextMenuRequested.connect(self.show_tree_context_menu)

        header = self.tree_widget.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in range(1, 6):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.tree_widget)

        # ── Панель фильтров / Filter bar ───────────────────────────
        filter_bar = QHBoxLayout()

        btn_all      = QPushButton("📚 Все");          btn_all.clicked.connect(self.show_all_files)
        btn_orphans  = QPushButton("🏝️ Сироты");       btn_orphans.clicked.connect(self.show_orphans)
        btn_hubs     = QPushButton("🌟 Хабы (≥5)");    btn_hubs.clicked.connect(self.show_hubs)
        btn_top_rank = QPushButton("🏆 Top PageRank"); btn_top_rank.clicked.connect(self.show_top_pagerank)

        self.word_filter = QSpinBox()
        self.word_filter.setPrefix("Слов ≥ ")
        self.word_filter.setMaximum(100000)
        self.word_filter.setSingleStep(100)
        self.word_filter.valueChanged.connect(self.apply_word_filter)

        filter_bar.addWidget(btn_all)
        filter_bar.addWidget(btn_orphans)
        filter_bar.addWidget(btn_hubs)
        filter_bar.addWidget(btn_top_rank)
        filter_bar.addWidget(self.word_filter)
        filter_bar.addStretch()

        layout.addLayout(filter_bar)
        return widget

    def create_tags_tab(self) -> QWidget:
        """
        Вкладка тегов: список тегов + файлы, содержащие выбранный тег.
        Tags tab: tag list + files containing the selected tag.
        """
        widget = QWidget()
        layout = QVBoxLayout(widget)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Левая часть: поиск + список тегов / Left: search + tag list ─
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        tag_search = QLineEdit()
        tag_search.setPlaceholderText("🔍 Поиск тега...")
        tag_search.textChanged.connect(self.filter_tags)
        left_layout.addWidget(tag_search)

        self.tags_list = QListWidget()
        self.tags_list.itemClicked.connect(self.on_tag_selected)
        left_layout.addWidget(self.tags_list)
        splitter.addWidget(left_widget)

        # ── Правая часть: файлы с выбранным тегом / Right: files with selected tag ─
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        self.tag_info_label = QLabel("Выберите тег")
        self.tag_info_label.setStyleSheet("font-weight: bold; font-size: 12pt;")
        right_layout.addWidget(self.tag_info_label)

        self.tag_files_list = QListWidget()
        self.tag_files_list.itemDoubleClicked.connect(self.open_selected_file)
        right_layout.addWidget(self.tag_files_list)

        splitter.addWidget(right_widget)
        layout.addWidget(splitter)
        return widget

    def create_yaml_tab(self) -> QWidget:
        """
        Вкладка YAML-метаданных: сбор, парсинг и визуализация front matter
        из всех файлов активного каталога.

        Три режима:
          0 — «По файлу»  : файловое дерево слева, ключи-значения справа
          1 — «По ключу»  : все уникальные ключи слева, значения по файлам справа
          2 — «Таблица»   : файлы × ключи как сводная QTableWidget
        """
        # ── Внутренние структуры данных для вкладки ────────────────
        # {filename: {flat_key: raw_value_str, ...}, ...}
        self._yaml_data: Dict[str, Dict[str, str]] = {}
        # Упорядоченный список всех уникальных ключей
        self._yaml_all_keys: List[str] = []

        widget = QWidget()
        root   = QVBoxLayout(widget)
        root.setSpacing(4)
        root.setContentsMargins(4, 4, 4, 4)

        # ── Верхняя панель ─────────────────────────────────────────
        top = QHBoxLayout()

        self._yaml_search = QLineEdit()
        self._yaml_search.setPlaceholderText("🔍 Поиск по ключу или значению...")
        self._yaml_search.textChanged.connect(self._yaml_on_search)
        self._yaml_search.setMaximumWidth(320)

        btn_yaml_refresh = QPushButton("🔄")
        btn_yaml_refresh.setFixedWidth(34)
        btn_yaml_refresh.setToolTip("Обновить YAML-индекс")
        btn_yaml_refresh.clicked.connect(self._yaml_refresh)

        btn_yaml_export = QPushButton("💾 Экспорт CSV")
        btn_yaml_export.setToolTip("Выгрузить сводную таблицу в CSV")
        btn_yaml_export.clicked.connect(self._yaml_export_csv)

        self._yaml_stats_label = QLabel("—")
        self._yaml_stats_label.setStyleSheet("color: #888; font-size: 11px;")

        top.addWidget(btn_yaml_refresh)
        top.addWidget(self._yaml_search)
        top.addWidget(btn_yaml_export)
        top.addStretch()
        top.addWidget(self._yaml_stats_label)
        root.addLayout(top)

        # ── Переключатель режимов ───────────────────────────────────
        self._yaml_mode_tabs = QTabBar()
        self._yaml_mode_tabs.addTab("📄 По файлу")
        self._yaml_mode_tabs.addTab("🔑 По ключу")
        self._yaml_mode_tabs.addTab("📊 Таблица")
        self._yaml_mode_tabs.currentChanged.connect(self._yaml_on_mode_change)
        root.addWidget(self._yaml_mode_tabs)

        # ── Стек страниц ────────────────────────────────────────────
        self._yaml_stack = QStackedWidget()
        root.addWidget(self._yaml_stack)

        self._yaml_stack.addWidget(self._yaml_build_by_file_page())
        self._yaml_stack.addWidget(self._yaml_build_by_key_page())
        self._yaml_stack.addWidget(self._yaml_build_table_page())

        return widget

    # ── Страница 0: По файлу ────────────────────────────────────────

    def _yaml_build_by_file_page(self) -> QWidget:
        page = QWidget()
        lay  = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Левое дерево файлов
        left = QWidget()
        ll   = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(2)

        lbl = QLabel("Файлы с YAML:")
        lbl.setStyleSheet("font-weight:600; font-size:11px; padding:2px 0;")
        ll.addWidget(lbl)

        self._yaml_file_tree = QTreeWidget()
        self._yaml_file_tree.setHeaderLabels(["Файл", "Ключей"])
        self._yaml_file_tree.setColumnWidth(0, 200)
        self._yaml_file_tree.setSortingEnabled(True)
        self._yaml_file_tree.setRootIsDecorated(False)
        self._yaml_file_tree.setAlternatingRowColors(True)
        self._yaml_file_tree.itemClicked.connect(self._yaml_on_file_selected)
        self._yaml_file_tree.itemDoubleClicked.connect(self._yaml_on_file_double_clicked)
        self._yaml_file_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._yaml_file_tree.customContextMenuRequested.connect(self._yaml_file_context_menu)
        ll.addWidget(self._yaml_file_tree)

        splitter.addWidget(left)

        # Правая панель деталей
        right = QWidget()
        rl    = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(2)

        self._yaml_detail_label = QLabel("Выберите файл")
        self._yaml_detail_label.setStyleSheet(
            "font-weight:600; font-size:11px; padding:2px 4px;"
        )
        rl.addWidget(self._yaml_detail_label)

        self._yaml_detail_tree = QTreeWidget()
        self._yaml_detail_tree.setHeaderLabels(["Ключ", "Значение", "Тип"])
        self._yaml_detail_tree.setColumnWidth(0, 160)
        self._yaml_detail_tree.setColumnWidth(1, 220)
        self._yaml_detail_tree.setAlternatingRowColors(True)
        self._yaml_detail_tree.setSortingEnabled(True)
        self._yaml_detail_tree.setRootIsDecorated(True)
        self._yaml_detail_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._yaml_detail_tree.customContextMenuRequested.connect(
            self._yaml_detail_context_menu
        )
        rl.addWidget(self._yaml_detail_tree)

        splitter.addWidget(right)
        splitter.setSizes([230, 500])
        lay.addWidget(splitter)
        return page

    # ── Страница 1: По ключу ────────────────────────────────────────

    def _yaml_build_by_key_page(self) -> QWidget:
        page = QWidget()
        lay  = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Список ключей
        left = QWidget()
        ll   = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(2)

        lbl = QLabel("Все ключи (по убыванию частоты):")
        lbl.setStyleSheet("font-weight:600; font-size:11px; padding:2px 0;")
        ll.addWidget(lbl)

        self._yaml_key_list = QListWidget()
        self._yaml_key_list.setAlternatingRowColors(True)
        self._yaml_key_list.itemClicked.connect(self._yaml_on_key_selected)
        ll.addWidget(self._yaml_key_list)
        splitter.addWidget(left)

        # Файлы + значения для ключа
        right = QWidget()
        rl    = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(2)

        self._yaml_key_detail_label = QLabel("Выберите ключ")
        self._yaml_key_detail_label.setStyleSheet(
            "font-weight:600; font-size:11px; padding:2px 4px;"
        )
        rl.addWidget(self._yaml_key_detail_label)

        self._yaml_key_values_tree = QTreeWidget()
        self._yaml_key_values_tree.setHeaderLabels(["Файл", "Значение"])
        self._yaml_key_values_tree.setColumnWidth(0, 200)
        self._yaml_key_values_tree.setAlternatingRowColors(True)
        self._yaml_key_values_tree.setSortingEnabled(True)
        self._yaml_key_values_tree.setRootIsDecorated(False)
        self._yaml_key_values_tree.itemDoubleClicked.connect(
            self._yaml_on_file_double_clicked
        )
        rl.addWidget(self._yaml_key_values_tree)

        splitter.addWidget(right)
        splitter.setSizes([200, 530])
        lay.addWidget(splitter)
        return page

    # ── Страница 2: Таблица ─────────────────────────────────────────

    def _yaml_build_table_page(self) -> QWidget:
        page = QWidget()
        lay  = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)

        # Фильтр ключей таблицы
        filter_bar = QHBoxLayout()
        filter_bar.addWidget(QLabel("Показывать ключи:"))

        self._yaml_table_key_filter = QLineEdit()
        self._yaml_table_key_filter.setPlaceholderText("все  (разделяйте запятой)")
        self._yaml_table_key_filter.textChanged.connect(self._yaml_rebuild_table)
        filter_bar.addWidget(self._yaml_table_key_filter)

        self._yaml_table_hide_empty = QCheckBox("Скрыть пустые строки")
        self._yaml_table_hide_empty.stateChanged.connect(self._yaml_rebuild_table)
        filter_bar.addWidget(self._yaml_table_hide_empty)

        filter_bar.addStretch()
        lay.addLayout(filter_bar)

        self._yaml_table = QTableWidget()
        self._yaml_table.setAlternatingRowColors(True)
        self._yaml_table.setSortingEnabled(True)
        self._yaml_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._yaml_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self._yaml_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self._yaml_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._yaml_table.customContextMenuRequested.connect(
            self._yaml_table_context_menu
        )
        lay.addWidget(self._yaml_table)
        return page

    # ── YAML-парсер ─────────────────────────────────────────────────

    @staticmethod
    def _parse_yaml_full(content: str) -> Dict[str, str]:
        """
        Парсит YAML front matter из содержимого файла.
        Возвращает плоский словарь с точечной нотацией для вложенных ключей:
          priority:
            index: 4522   →  'priority.index': '4522'
        Поддерживает:
          - Вложенные секции (любая глубина)
          - Массивы [a, b, c]
          - Булевы true/false, null/none/unknown/~
          - Числа (целые и float)
          - Цитированные строки
        """
        m = re.match(r'^---[ \t]*\n([\s\S]*?)\n---[ \t]*(?:\n|$)', content)
        if not m:
            return {}

        result: Dict[str, str] = {}
        # Стек: (indent_level, prefix_str)
        stack: List[tuple] = [(-1, '')]

        for raw in m.group(1).split('\n'):
            if not raw.strip() or raw.strip().startswith('#'):
                continue

            indent  = len(raw) - len(raw.lstrip())
            trimmed = raw.strip()

            colon = trimmed.find(':')
            if colon < 0:
                continue

            key    = trimmed[:colon].strip()
            val    = trimmed[colon + 1:].strip()

            # Откатываем стек до нужного уровня отступа
            while len(stack) > 1 and stack[-1][0] >= indent:
                stack.pop()

            prefix   = stack[-1][1]
            full_key = f"{prefix}.{key}" if prefix else key

            if val == '':
                # Начало вложенной секции
                stack.append((indent, full_key))
            else:
                result[full_key] = val

        return result

    @staticmethod
    def _yaml_type_label(val: str) -> str:
        """Возвращает строку-тип для отображения в колонке «Тип»."""
        if val in ('true', 'false'):
            return 'bool'
        if re.match(r'^(null|none|unknown|~)$', val, re.IGNORECASE):
            return 'null'
        if re.match(r'^-?\d+$', val):
            return 'int'
        if re.match(r'^-?\d+\.\d+$', val):
            return 'float'
        if val.startswith('[') and val.endswith(']'):
            n = len([x for x in val[1:-1].split(',') if x.strip()])
            return f'array[{n}]'
        if (val.startswith('"') and val.endswith('"')) or \
           (val.startswith("'") and val.endswith("'")):
            return 'str'
        return 'str'

    def _yaml_color_for_type(self, t: str) -> Optional[QColor]:
        """Цвет ячейки по типу значения с учётом активной темы."""
        yc = _get_bl_theme(self.current_theme)['yaml']
        if t == 'bool':               return QColor(yc['bool_bg'])
        if t == 'null':               return QColor(yc['null_bg'])
        if t in ('int', 'float'):     return QColor(yc['num_bg'])
        if t.startswith('array'):     return QColor(yc['array_bg'])
        return None

    # ── Сборка данных ────────────────────────────────────────────────

    def _yaml_collect(self) -> Dict[str, Dict[str, str]]:
        """
        Проходит по всем узлам базы данных, читает файлы и парсит YAML.
        Возвращает {filename: {flat_key: value}}.
        """
        result: Dict[str, Dict[str, str]] = {}
        for name, node in self.database.nodes.items():
            try:
                with open(node.file_path, 'r', encoding='utf-8') as fh:
                    content = fh.read()
                parsed = self.database.__class__.__mro__  # just to reference db
                parsed = BacklinkPanel._parse_yaml_full(content)
                if parsed:
                    result[name] = parsed
            except Exception:
                pass
        return result

    def _yaml_refresh(self):
        """Пересобирает YAML-индекс и обновляет все три страницы."""
        self._yaml_stats_label.setText("⏳ Сбор данных...")
        QApplication.processEvents()

        self._yaml_data = self._yaml_collect()

        # Собираем все уникальные ключи, сортируем по частоте убывания
        freq: Dict[str, int] = Counter()
        for kv in self._yaml_data.values():
            for k in kv:
                freq[k] += 1
        self._yaml_all_keys = [k for k, _ in freq.most_common()]

        total_files = len(self._yaml_data)
        total_keys  = len(self._yaml_all_keys)
        total_vals  = sum(len(v) for v in self._yaml_data.values())
        self._yaml_stats_label.setText(
            f"📁 {total_files} файлов  ·  🔑 {total_keys} уникальных ключей  ·  "
            f"✏️ {total_vals} значений"
        )

        self._yaml_populate_file_tree()
        self._yaml_populate_key_list()
        self._yaml_rebuild_table()

    def _yaml_on_mode_change(self, idx: int):
        self._yaml_stack.setCurrentIndex(idx)
        # Лениво строим данные при первом заходе
        if not self._yaml_data:
            self._yaml_refresh()

    # ── Страница 0: наполнение ──────────────────────────────────────

    def _yaml_populate_file_tree(self, filter_text: str = ''):
        self._yaml_file_tree.clear()
        ft = filter_text.lower()

        for fname, kv in sorted(self._yaml_data.items()):
            # Фильтрация
            if ft and ft not in fname.lower():
                if not any(ft in k.lower() or ft in v.lower() for k, v in kv.items()):
                    continue

            item = QTreeWidgetItem([fname, str(len(kv))])
            item.setData(0, Qt.ItemDataRole.UserRole, fname)
            # Подсвечиваем файлы без тегов и статуса
            has_tags   = any('tag' in k.lower() for k in kv)
            has_status = any('status' in k.lower() for k in kv)
            if not has_tags:
                item.setForeground(0, QColor('#888'))
            if has_status:
                status_val = next((v for k, v in kv.items() if 'status' in k.lower()), '')
                item.setToolTip(0, f"status: {status_val}")
            self._yaml_file_tree.addTopLevelItem(item)

    def _yaml_on_file_selected(self, item: QTreeWidgetItem, _col: int = 0):
        fname = item.data(0, Qt.ItemDataRole.UserRole)
        if not fname:
            return
        self._yaml_show_file_details(fname)

    def _yaml_on_file_double_clicked(self, item: QTreeWidgetItem, _col: int = 0):
        fname = item.data(0, Qt.ItemDataRole.UserRole)
        if not fname:
            return
        node = self.database.nodes.get(fname)
        if node:
            self.file_opened.emit(node.file_path)

    def _yaml_show_file_details(self, fname: str):
        """Заполняет правое дерево ключ-значение для выбранного файла."""
        self._yaml_detail_tree.clear()
        kv = self._yaml_data.get(fname, {})
        if not kv:
            self._yaml_detail_label.setText(f"{fname}  (нет YAML)")
            return

        self._yaml_detail_label.setText(f"📋 {fname}  —  {len(kv)} ключей")

        # Группируем по первому сегменту (секции)
        sections: Dict[str, Dict[str, str]] = {}
        flat: Dict[str, str] = {}
        for k, v in sorted(kv.items()):
            if '.' in k:
                sec, rest = k.split('.', 1)
                sections.setdefault(sec, {})[rest] = v
            else:
                flat[k] = v

        def _make_item(key: str, val: str, parent=None) -> QTreeWidgetItem:
            t = self._yaml_type_label(val)
            display_val = val
            if val.startswith('"') or val.startswith("'"):
                display_val = val[1:-1]
            it = QTreeWidgetItem([key, display_val, t])
            it.setData(0, Qt.ItemDataRole.UserRole, val)
            it.setToolTip(1, val)
            color = self._yaml_color_for_type(t)
            if color:
                it.setBackground(1, color)
            return it

        # Плоские ключи сначала
        for k, v in sorted(flat.items()):
            self._yaml_detail_tree.addTopLevelItem(_make_item(k, v))

        # Затем секции как раскрываемые узлы
        for sec, sub_kv in sorted(sections.items()):
            sec_item = QTreeWidgetItem([sec, f"({len(sub_kv)} полей)", 'section'])
            sec_item.setExpanded(True)
            sec_item.setForeground(0, QColor(_get_bl_theme(self.current_theme)['yaml']['section']))
            sec_item.setForeground(2, QColor(_get_bl_theme(self.current_theme)['yaml']['muted']))
            self._yaml_detail_tree.addTopLevelItem(sec_item)
            for sk, sv in sorted(sub_kv.items()):
                sec_item.addChild(_make_item(sk, sv))

        self._yaml_detail_tree.expandAll()

    def _yaml_file_context_menu(self, pos: QPoint):
        item = self._yaml_file_tree.itemAt(pos)
        if not item:
            return
        fname = item.data(0, Qt.ItemDataRole.UserRole)
        menu  = QMenu(self)
        menu.addAction("📂 Открыть файл",
                       lambda: self._yaml_open_file(fname))
        menu.addAction("📋 Копировать YAML",
                       lambda: self._yaml_copy_full(fname))
        menu.exec(self._yaml_file_tree.mapToGlobal(pos))

    def _yaml_detail_context_menu(self, pos: QPoint):
        item = self._yaml_detail_tree.itemAt(pos)
        if not item:
            return
        val = item.data(0, Qt.ItemDataRole.UserRole) or item.text(1)
        menu = QMenu(self)
        menu.addAction("📋 Копировать значение",
                       lambda: QApplication.clipboard().setText(str(val)))
        menu.addAction("📋 Копировать ключ",
                       lambda: QApplication.clipboard().setText(item.text(0)))
        menu.exec(self._yaml_detail_tree.mapToGlobal(pos))

    # ── Страница 1: наполнение ──────────────────────────────────────

    def _yaml_populate_key_list(self):
        self._yaml_key_list.clear()
        freq: Dict[str, int] = Counter()
        for kv in self._yaml_data.values():
            for k in kv:
                freq[k] += 1

        for key in self._yaml_all_keys:
            count = freq.get(key, 0)
            it = QListWidgetItem(f"{key}  ({count})")
            it.setData(Qt.ItemDataRole.UserRole, key)
            it.setToolTip(f"Встречается в {count} файлах")
            if count == len(self._yaml_data):
                it.setForeground(QColor('#4ec94e'))   # в каждом файле
            elif count == 1:
                it.setForeground(QColor('#888'))       # в одном файле
            self._yaml_key_list.addItem(it)

    def _yaml_on_key_selected(self, item: QListWidgetItem):
        key = item.data(Qt.ItemDataRole.UserRole)
        if not key:
            return
        self._yaml_key_values_tree.clear()
        self._yaml_key_detail_label.setText(f"🔑 {key}")

        vals: List[tuple] = []
        for fname, kv in self._yaml_data.items():
            if key in kv:
                vals.append((fname, kv[key]))

        # Группируем по уникальным значениям
        value_groups: Dict[str, List[str]] = {}
        for fname, val in vals:
            value_groups.setdefault(val, []).append(fname)

        for val, fnames in sorted(value_groups.items(),
                                  key=lambda x: -len(x[1])):
            t = self._yaml_type_label(val)
            display_val = val[1:-1] if (
                val.startswith('"') or val.startswith("'")) else val

            if len(fnames) > 1:
                # Группирующий родительский узел
                group_item = QTreeWidgetItem(
                    [f"({len(fnames)} файлов)", display_val]
                )
                group_item.setForeground(0, QColor(_get_bl_theme(self.current_theme)['yaml']['section']))
                color = self._yaml_color_for_type(t)
                if color:
                    group_item.setBackground(1, color)
                group_item.setExpanded(True)
                self._yaml_key_values_tree.addTopLevelItem(group_item)
                for fn in sorted(fnames):
                    child = QTreeWidgetItem([fn, display_val])
                    child.setData(0, Qt.ItemDataRole.UserRole, fn)
                    group_item.addChild(child)
            else:
                it = QTreeWidgetItem([fnames[0], display_val])
                it.setData(0, Qt.ItemDataRole.UserRole, fnames[0])
                color = self._yaml_color_for_type(t)
                if color:
                    it.setBackground(1, color)
                self._yaml_key_values_tree.addTopLevelItem(it)

        self._yaml_key_values_tree.resizeColumnToContents(0)

    # ── Страница 2: таблица ─────────────────────────────────────────

    def _yaml_rebuild_table(self):
        """Строит сводную матрицу файлы × ключи."""
        if not self._yaml_data:
            return

        # Определяем видимые ключи
        key_filter_text = self._yaml_table_key_filter.text().strip()
        if key_filter_text:
            wanted = [k.strip() for k in key_filter_text.split(',') if k.strip()]
            visible_keys = [k for k in self._yaml_all_keys
                            if any(w.lower() in k.lower() for w in wanted)]
        else:
            visible_keys = list(self._yaml_all_keys)

        hide_empty = self._yaml_table_hide_empty.isChecked()

        # Определяем видимые строки
        file_names = sorted(self._yaml_data.keys())
        if hide_empty:
            file_names = [f for f in file_names
                          if any(k in self._yaml_data[f] for k in visible_keys)]

        self._yaml_table.setUpdatesEnabled(False)
        self._yaml_table.clearContents()
        self._yaml_table.setRowCount(len(file_names))
        self._yaml_table.setColumnCount(len(visible_keys) + 1)   # +1 для имени файла

        headers = ['Файл'] + visible_keys
        self._yaml_table.setHorizontalHeaderLabels(headers)

        for row, fname in enumerate(file_names):
            # Колонка «Файл»
            fi = QTableWidgetItem(fname)
            fi.setData(Qt.ItemDataRole.UserRole, fname)
            fi.setFlags(fi.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self._yaml_table.setItem(row, 0, fi)

            kv = self._yaml_data.get(fname, {})
            for col, key in enumerate(visible_keys, start=1):
                val = kv.get(key, '')
                display = val
                if val.startswith('"') or val.startswith("'"):
                    display = val[1:-1]
                cell = QTableWidgetItem(display)
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                cell.setToolTip(val)
                if val:
                    t = self._yaml_type_label(val)
                    color = self._yaml_color_for_type(t)
                    if color:
                        cell.setBackground(color)
                else:
                    cell.setForeground(QColor('#555'))
                    cell.setText('—')
                self._yaml_table.setItem(row, col, cell)

        self._yaml_table.resizeRowsToContents()
        self._yaml_table.setUpdatesEnabled(True)

    def _yaml_table_context_menu(self, pos: QPoint):
        item = self._yaml_table.itemAt(pos)
        if not item:
            return
        val  = item.toolTip() or item.text()
        fname = ''
        row = self._yaml_table.currentRow()
        if row >= 0:
            fi = self._yaml_table.item(row, 0)
            if fi:
                fname = fi.data(Qt.ItemDataRole.UserRole) or fi.text()

        menu = QMenu(self)
        if fname:
            menu.addAction("📂 Открыть файл",
                           lambda: self._yaml_open_file(fname))
        menu.addAction("📋 Копировать значение",
                       lambda: QApplication.clipboard().setText(val))
        if fname:
            menu.addAction("📋 Копировать весь YAML",
                           lambda: self._yaml_copy_full(fname))
        menu.exec(self._yaml_table.mapToGlobal(pos))

    # ── Поиск ───────────────────────────────────────────────────────

    def _yaml_on_search(self, text: str):
        """Фильтрует текущий активный вид по тексту поиска."""
        mode = self._yaml_mode_tabs.currentIndex()
        if mode == 0:
            self._yaml_populate_file_tree(text)
        elif mode == 1:
            self._yaml_filter_key_list(text)
        elif mode == 2:
            self._yaml_table_key_filter.setText(text)

    def _yaml_filter_key_list(self, text: str):
        ft = text.lower()
        for i in range(self._yaml_key_list.count()):
            it = self._yaml_key_list.item(i)
            key = it.data(Qt.ItemDataRole.UserRole) or ''
            it.setHidden(ft != '' and ft not in key.lower())

    # ── Вспомогательные действия ────────────────────────────────────

    def _yaml_open_file(self, fname: str):
        node = self.database.nodes.get(fname)
        if node:
            self.file_opened.emit(node.file_path)

    def _yaml_copy_full(self, fname: str):
        """Копирует весь YAML блок файла в буфер обмена."""
        node = self.database.nodes.get(fname)
        if not node:
            return
        try:
            with open(node.file_path, 'r', encoding='utf-8') as fh:
                content = fh.read()
            m = re.match(r'^(---[\s\S]*?---)', content)
            if m:
                QApplication.clipboard().setText(m.group(1))
        except Exception:
            pass

    def _yaml_export_csv(self):
        """Экспортирует сводную таблицу в CSV-файл."""
        if not self._yaml_data:
            QMessageBox.information(self, "YAML", "Нет данных для экспорта.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить CSV", "yaml_metadata.csv",
            "CSV файлы (*.csv)"
        )
        if not path:
            return

        import csv
        keys = self._yaml_all_keys
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['file'] + keys)
                for fname in sorted(self._yaml_data):
                    kv = self._yaml_data[fname]
                    row = [fname] + [kv.get(k, '') for k in keys]
                    writer.writerow(row)
            self._yaml_stats_label.setText(f"✅ Экспортировано: {path}")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def create_analytics_tab(self) -> QWidget:
        """
        Вкладка аналитики: генерация отчётов по кнопке.
        Analytics tab: on-demand report generation.
        """
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # ── Кнопки отчётов / Report buttons ───────────────────────
        report_bar = QHBoxLayout()

        btn_stats   = QPushButton("📊 Общая статистика"); btn_stats.clicked.connect(self.show_general_stats)
        btn_network = QPushButton("🕸️ Сетевой анализ");   btn_network.clicked.connect(self.show_network_analysis)
        btn_tl      = QPushButton("📅 Временная шкала");  btn_tl.clicked.connect(self.show_timeline_analysis)
        btn_export  = QPushButton("💾 Экспорт данных");   btn_export.clicked.connect(self.export_data)

        report_bar.addWidget(btn_stats)
        report_bar.addWidget(btn_network)
        report_bar.addWidget(btn_tl)
        report_bar.addWidget(btn_export)
        report_bar.addStretch()

        layout.addLayout(report_bar)

        # ── Область отчёта / Report area ──────────────────────────
        self.analytics_view = QTextBrowser()
        self.analytics_view.setOpenExternalLinks(False)
        self.analytics_view.anchorClicked.connect(self.on_link_clicked)
        layout.addWidget(self.analytics_view)

        return widget

    def create_issues_tab(self) -> QWidget:
        """
        Вкладка проблем: битые ссылки, сироты, длинные имена.
        Issues tab: broken links, orphans, long file names.
        """
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # ── Панель действий / Action bar ──────────────────────────
        action_bar = QHBoxLayout()

        btn_check     = QPushButton("🔍 Проверить проблемы")
        btn_fix_broken = QPushButton("🔧 Исправить битые")
        btn_check.clicked.connect(self.check_issues)
        btn_fix_broken.clicked.connect(self.suggest_fixes)

        action_bar.addWidget(btn_check)
        action_bar.addWidget(btn_fix_broken)
        action_bar.addStretch()

        layout.addLayout(action_bar)

        # ── Список проблем / Issues tree ──────────────────────────
        self.issues_tree = QTreeWidget()
        self.issues_tree.setHeaderLabels(["Тип", "Описание", "Файл"])
        self.issues_tree.itemDoubleClicked.connect(self.on_issue_clicked)
        layout.addWidget(self.issues_tree)

        return widget

    def create_settings_tab(self) -> QWidget:
        """
        Вкладка настроек графа: физика, рёбра, узлы, тема.
        Graph settings tab: physics, edges, nodes, theme.
        """
        widget      = QWidget()
        main_layout = QVBoxLayout(widget)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        settings_widget = QWidget()
        settings_layout = QVBoxLayout(settings_widget)

        # ── Физика / Physics ───────────────────────────────────────
        physics_group = QGroupBox("⚡ Физика")
        physics_group.setCheckable(True)
        physics_group.setChecked(self.graph_settings['physics_enabled'])
        physics_group.toggled.connect(lambda v: self.update_setting('physics_enabled', v))

        physics_layout = QGridLayout()

        physics_layout.addWidget(QLabel("Алгоритм:"), 0, 0)
        solver_combo = QComboBox()
        solver_combo.addItems(['forceAtlas2Based', 'barnesHut', 'repulsion', 'hierarchicalRepulsion'])
        solver_combo.setCurrentText(self.graph_settings['physics_solver'])
        solver_combo.currentTextChanged.connect(lambda v: self.update_setting('physics_solver', v))
        physics_layout.addWidget(solver_combo, 0, 1)

        def _add_spin(label, row, key, mn, mx, step=1, double=False):
            physics_layout.addWidget(QLabel(label), row, 0)
            spin = (QDoubleSpinBox if double else QSpinBox)()
            spin.setRange(mn, mx)
            if double:
                spin.setSingleStep(step)
            spin.setValue(self.graph_settings[key])
            spin.valueChanged.connect(lambda v: self.update_setting(key, v))
            physics_layout.addWidget(spin, row, 1)

        _add_spin("Гравитация:",           1, 'gravitational_constant',   -1000,  0)
        _add_spin("Центр. гравитация:",    2, 'central_gravity',           0.0,   1.0,   0.01, double=True)
        _add_spin("Длина пружины:",        3, 'spring_length',             50,    500)
        _add_spin("Жесткость пружины:",    4, 'spring_constant',           0.0,   1.0,   0.01, double=True)
        _add_spin("Демпфирование:",        5, 'damping',                   0.0,   1.0,   0.05, double=True)
        _add_spin("Итерации стабилизации:", 6, 'stabilization_iterations', 50,    500,   25)

        physics_group.setLayout(physics_layout)
        settings_layout.addWidget(physics_group)

        # ── Рёбра / Edges ──────────────────────────────────────────
        edges_group  = QGroupBox("🔗 Рёбра")
        edges_layout = QGridLayout()

        edges_layout.addWidget(QLabel("Тип изгиба:"), 0, 0)
        smooth_combo = QComboBox()
        smooth_combo.addItems([
            'curvedCW', 'curvedCCW', 'cubicBezier', 'discrete',
            'diagonalCross', 'straightCross', 'horizontal', 'vertical',
            'curvedSame', 'straight',
        ])
        smooth_combo.setCurrentText(self.graph_settings['edge_smooth_type'])
        smooth_combo.currentTextChanged.connect(lambda v: self.update_setting('edge_smooth_type', v))
        edges_layout.addWidget(smooth_combo, 0, 1)

        edges_layout.addWidget(QLabel("Сила изгиба:"), 1, 0)
        roundness_spin = QDoubleSpinBox()
        roundness_spin.setRange(0, 1)
        roundness_spin.setSingleStep(0.05)
        roundness_spin.setValue(self.graph_settings['edge_roundness'])
        roundness_spin.valueChanged.connect(lambda v: self.update_setting('edge_roundness', v))
        edges_layout.addWidget(roundness_spin, 1, 1)

        arrows_check = QCheckBox("Показывать стрелки")
        arrows_check.setChecked(self.graph_settings['show_arrows'])
        arrows_check.toggled.connect(lambda v: self.update_setting('show_arrows', v))
        edges_layout.addWidget(arrows_check, 2, 0, 1, 2)

        gradient_check = QCheckBox("Градиент на рёбрах")
        gradient_check.setChecked(self.graph_settings['edge_gradient'])
        gradient_check.toggled.connect(lambda v: self.update_setting('edge_gradient', v))
        edges_layout.addWidget(gradient_check, 3, 0, 1, 2)

        edges_group.setLayout(edges_layout)
        settings_layout.addWidget(edges_group)

        # ── Узлы / Nodes ───────────────────────────────────────────
        nodes_group  = QGroupBox("📦 Узлы")
        nodes_layout = QGridLayout()

        nodes_layout.addWidget(QLabel("Базовый размер:"), 0, 0)
        node_size_spin = QSpinBox()
        node_size_spin.setRange(5, 30)
        node_size_spin.setValue(self.graph_settings['node_size_base'])
        node_size_spin.valueChanged.connect(lambda v: self.update_setting('node_size_base', v))
        nodes_layout.addWidget(node_size_spin, 0, 1)

        nodes_layout.addWidget(QLabel("Множитель размера:"), 1, 0)
        node_mult_spin = QDoubleSpinBox()
        node_mult_spin.setRange(0.5, 5)
        node_mult_spin.setSingleStep(0.5)
        node_mult_spin.setValue(self.graph_settings['node_size_multiplier'])
        node_mult_spin.valueChanged.connect(lambda v: self.update_setting('node_size_multiplier', v))
        nodes_layout.addWidget(node_mult_spin, 1, 1)

        nodes_layout.addWidget(QLabel("Размер шрифта:"), 2, 0)
        label_size_spin = QSpinBox()
        label_size_spin.setRange(8, 24)
        label_size_spin.setValue(self.graph_settings['label_size'])
        label_size_spin.valueChanged.connect(lambda v: self.update_setting('label_size', v))
        nodes_layout.addWidget(label_size_spin, 2, 1)

        labels_check = QCheckBox("Показывать подписи")
        labels_check.setChecked(self.graph_settings['show_labels'])
        labels_check.toggled.connect(lambda v: self.update_setting('show_labels', v))
        nodes_layout.addWidget(labels_check, 3, 0, 1, 2)

        nodes_group.setLayout(nodes_layout)
        settings_layout.addWidget(nodes_group)

        # ── Тема / Theme ───────────────────────────────────────────
        theme_group  = QGroupBox("🎨 Тема панели")
        theme_layout = QVBoxLayout()

        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Тема:"))
        theme_combo = QComboBox()
        theme_combo.addItems(list(BACKLINK_THEMES.keys()))
        theme_combo.setCurrentText(self.current_theme)
        theme_combo.currentTextChanged.connect(self.apply_theme)
        theme_row.addWidget(theme_combo)
        theme_row.addStretch()
        theme_layout.addLayout(theme_row)

        theme_group.setLayout(theme_layout)
        settings_layout.addWidget(theme_group)

        # ── Кнопки управления настройками / Settings control buttons
        buttons_layout = QHBoxLayout()

        btn_apply   = QPushButton("🔄 Применить");       btn_apply.clicked.connect(self.apply_graph_settings)
        btn_reset   = QPushButton("↺ Сбросить");         btn_reset.clicked.connect(self.reset_graph_settings)
        btn_default = QPushButton("⭐ По умолчанию");    btn_default.clicked.connect(self.set_default_graph_settings)

        buttons_layout.addWidget(btn_apply)
        buttons_layout.addWidget(btn_reset)
        buttons_layout.addWidget(btn_default)
        buttons_layout.addStretch()

        settings_layout.addLayout(buttons_layout)
        settings_layout.addStretch()

        scroll.setWidget(settings_widget)
        main_layout.addWidget(scroll)
        return widget

    # ─────────────────────────────────────────────────────────────
    # Управление настройками графа / Graph settings management
    # ─────────────────────────────────────────────────────────────

    def update_setting(self, key: str, value):
        """Обновляет одну настройку графа. / Updates a single graph setting."""
        self.graph_settings[key] = value

    def apply_graph_settings(self):
        """Применяет текущие настройки к графу. / Applies current settings to the graph."""
        self.update_graph()
        self.status_label.setText("⚙️ Настройки графа применены")

    def reset_graph_settings(self):
        """Перерендеривает граф с сохранёнными настройками. / Re-renders graph with saved settings."""
        self.update_graph()
        self.status_label.setText("↺ Настройки сброшены")

    def set_default_graph_settings(self):
        """
        Сбрасывает настройки к заводским значениям и пересоздаёт вкладку.
        Resets settings to factory defaults and recreates the settings tab.
        """
        self.graph_settings = {
            'physics_enabled':          True,
            'physics_solver':           'forceAtlas2Based',
            'gravitational_constant':   -150,
            'central_gravity':          0.01,
            'spring_length':            150,
            'spring_constant':          0.05,
            'damping':                  0.4,
            'edge_smooth_type':         'curvedCW',
            'edge_roundness':           0.15,
            'edge_gradient':            True,
            'node_size_base':           10,
            'node_size_multiplier':     2,
            'show_arrows':              True,
            'dark_mode':                False,
            'show_labels':              True,
            'label_size':               14,
            'stabilization_iterations': 200,
        }

        # Пересоздаём вкладку настроек чтобы контролы отразили новые значения
        # Recreate the settings tab so all controls reflect the new values
        self.tabs.removeTab(self.tabs.count() - 1)
        self.tabs.addTab(self.create_settings_tab(), "⚙️ Настройки")

        self.update_graph()
        self.status_label.setText("⭐ Установлены настройки по умолчанию")

    # ─────────────────────────────────────────────────────────────
    # Обновление содержимого / Content updates
    # ─────────────────────────────────────────────────────────────

    # YAML_TAB_INDEX = 3  (📄 Текущий=0, 🗺️ Обзор=1, 🏷️ Теги=2, 📋 YAML=3, ...)
    _YAML_TAB_INDEX = 3

    def _on_tab_switched(self, index: int):
        """Ленивая загрузка YAML-вкладки при первом открытии."""
        if index == self._YAML_TAB_INDEX and not self._yaml_data:
            self._yaml_refresh()

    def update_content(self):
        """
        Обновляет все вкладки и граф при смене файла или пересканировании.
        Updates all tabs and the graph on file change or database rescan.
        """
        if not hasattr(self, 'current_file') or self.current_file is None:
            # Файл не выбран — показываем заглушку / No file selected — show placeholder
            self.current_file_info.setHtml("<p><i>Файл не выбран</i></p>")
            self.backlinks_list.clear()
            self.outgoing_list.clear()
            return

        self.update_current_file_tab()
        self.update_overview_tab()
        self.update_tags_tab()
        self.update_graph()
        self.update_status()

    def update_current_file_tab(self):
        """
        Заполняет вкладку текущего файла метаданными и списками ссылок.
        Populates the current-file tab with metadata and link lists.
        """
        self.backlinks_list.clear()
        self.outgoing_list.clear()

        if not self.current_file:
            self.current_file_info.setHtml("<p><i>Файл не выбран</i></p>")
            return

        file_name = os.path.splitext(os.path.basename(self.current_file))[0]

        if file_name not in self.database.nodes:
            self.current_file_info.setHtml(
                f"<p><i>Файл {file_name} не найден в базе</i></p>"
            )
            return

        node = self.database.nodes[file_name]

        # ── Информационный блок / Info block ──────────────────────
        info_html = f"""
        <div style="font-family: sans-serif; padding: 10px;">
            <h3>📄 {file_name}</h3>
            <p>
                <b>Слов:</b> {node.word_count} |
                <b>Связей:</b> {node.total_connections()} |
                <b>PageRank:</b> {node.pagerank:.4f}
            </p>
        """

        if node.tags:
            tags_html = " ".join(
                f"<span style='background:#3498db;color:white;padding:2px 6px;border-radius:3px;margin:2px;'>#{tag}</span>"
                for tag in sorted(node.tags)
            )
            info_html += f"<p><b>Теги:</b> {tags_html}</p>"

        if node.aliases:
            info_html += f"<p><b>Алиасы:</b> {', '.join(sorted(node.aliases))}</p>"

        info_html += "</div>"
        self.current_file_info.setHtml(info_html)

        # ── Входящие ссылки / Incoming links ─────────────────────
        backlinks = self.database.get_backlinks(self.current_file)
        for link in backlinks:
            # Помечаем важные узлы звёздочкой / Mark high-rank nodes with a star
            icon = "⭐" if (link in self.database.nodes and self.database.nodes[link].pagerank > 0.01) else "🔗"
            item = QListWidgetItem(f"{icon} {link}")
            item.setData(Qt.ItemDataRole.UserRole, link)
            self.backlinks_list.addItem(item)

        if not backlinks:
            item = QListWidgetItem("Нет входящих ссылок")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            item.setForeground(QColor("#999"))
            self.backlinks_list.addItem(item)

        # ── Исходящие ссылки / Outgoing links ────────────────────
        outgoing = self.database.get_outgoing_links(self.current_file)
        for link in outgoing:
            exists = link in self.database.nodes
            icon   = "✅" if exists else "❌"

            item = QListWidgetItem(f"{icon} {link}")
            item.setData(Qt.ItemDataRole.UserRole, link)

            if not exists:
                item.setForeground(QColor("#e74c3c"))
                item.setToolTip("Битая ссылка")

            self.outgoing_list.addItem(item)

        if not outgoing:
            item = QListWidgetItem("Нет исходящих ссылок")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            item.setForeground(QColor("#999"))
            self.outgoing_list.addItem(item)

    def update_overview_tab(self):
        """
        Перестраивает таблицу всех файлов с цветовой индикацией.
        Rebuilds the all-files table with color coding.
        """
        self.tree_widget.clear()

        for name, node in sorted(self.database.nodes.items()):
            item = QTreeWidgetItem([
                name,
                str(len(node.incoming_links)),
                str(len(node.outgoing_links)),
                str(node.total_connections()),
                str(node.word_count),
                f"{node.pagerank:.4f}",
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, node.file_path)

            # ── Цветовая индикация / Color coding ──────────────────
            if node.total_connections() == 0:
                item.setForeground(0, QColor("#95a5a6"))  # Серый — сирота / grey — orphan
            elif node.pagerank > 0.01:
                item.setForeground(0, QColor("#e74c3c"))  # Красный — важный / red — high rank
            elif node.total_connections() >= 5:
                item.setForeground(0, QColor("#3498db"))  # Синий — хаб / blue — hub

            self.tree_widget.addTopLevelItem(item)

    def update_tags_tab(self):
        """
        Обновляет список тегов, отсортированных по популярности.
        Updates the tag list sorted by usage frequency.
        """
        self.tags_list.clear()

        tag_counts = Counter()
        for node in self.database.nodes.values():
            tag_counts.update(node.tags)

        for tag, count in tag_counts.most_common():
            item = QListWidgetItem(f"#{tag} ({count})")
            item.setData(Qt.ItemDataRole.UserRole, tag)

            # Размер шрифта пропорционален популярности / Font size scales with popularity
            font = item.font()
            if count > 10:
                font.setPointSize(12)
                font.setBold(True)
            elif count > 5:
                font.setPointSize(11)
            item.setFont(font)

            self.tags_list.addItem(item)

    def update_graph(self):
        """Перерисовывает интерактивный граф. / Redraws the interactive graph."""
        graph_data = self.database.export_graph_data('vis')
        self.graph_view.setHtml(self.generate_graph_html(graph_data))

    def update_status(self):
        """Обновляет строку статуса внизу окна. / Updates the bottom status bar."""
        stats = self.database.get_stats()
        self.status_label.setText(
            f"📚 {stats.get('total_files', 0)} файлов | "
            f"🔗 {stats.get('total_links', 0)} ссылок | "
            f"🏷️ {stats.get('total_tags', 0)} тегов | "
            f"⚠️ {stats.get('broken_links', 0)} битых | "
            f"⏱️ {stats.get('scan_duration', 0):.2f}с"
        )

    # ─────────────────────────────────────────────────────────────
    # Действия / Actions
    # ─────────────────────────────────────────────────────────────

    def refresh_database(self):
        """Пересканирует базу знаний. / Rescans the knowledge base."""
        self.status_label.setText("⏳ Сканирование...")
        self.progress_bar.setVisible(True)
        QApplication.processEvents()

        self.database.scan_directory(use_cache=False)
        self.update_content()

        self.progress_bar.setVisible(False)
        self.status_label.setText("✅ База обновлена")

    def smart_search(self, query: str):
        """
        Фильтрует таблицу обзора по результатам умного поиска.
        Filters the overview table using smart search results.
        """
        if not query or len(query) < 2:
            self.update_overview_tab()
            return

        self.tree_widget.clear()
        results = self.database.search_content(query)

        for name, score in results[:50]:  # Топ-50 / Top-50 results
            node = self.database.nodes[name]
            item = QTreeWidgetItem([
                f"{name} (⭐{score})",
                str(len(node.incoming_links)),
                str(len(node.outgoing_links)),
                str(node.total_connections()),
                str(node.word_count),
                f"{node.pagerank:.4f}",
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, node.file_path)
            self.tree_widget.addTopLevelItem(item)

        self.status_label.setText(f"🔍 Найдено: {len(results)}")

    def show_all_files(self):
        """Сбрасывает фильтры и показывает все файлы. / Clears filters and shows all files."""
        self.update_overview_tab()
        self.status_label.setText("📚 Показаны все файлы")

    def show_orphans(self):
        """Показывает только файлы-сироты. / Shows only orphan files."""
        self.tree_widget.clear()
        orphans = self.database.get_orphans()

        for name in orphans:
            node = self.database.nodes[name]
            item = QTreeWidgetItem([name, "0", "0", "0", str(node.word_count), f"{node.pagerank:.4f}"])
            item.setData(0, Qt.ItemDataRole.UserRole, node.file_path)
            item.setForeground(0, QColor("#95a5a6"))
            self.tree_widget.addTopLevelItem(item)

        self.status_label.setText(f"🏝️ Найдено сирот: {len(orphans)}")

    def show_hubs(self):
        """Показывает файлы-хабы (≥5 связей). / Shows hub files (≥5 connections)."""
        self.tree_widget.clear()
        hubs = self.database.get_hubs(5)

        for name, count in hubs:
            node = self.database.nodes[name]
            item = QTreeWidgetItem([
                name,
                str(len(node.incoming_links)),
                str(len(node.outgoing_links)),
                str(count),
                str(node.word_count),
                f"{node.pagerank:.4f}",
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, node.file_path)
            item.setForeground(0, QColor("#3498db"))
            self.tree_widget.addTopLevelItem(item)

        self.status_label.setText(f"🌟 Найдено хабов: {len(hubs)}")

    def show_top_pagerank(self):
        """Показывает топ-20 файлов по PageRank. / Shows top-20 files by PageRank."""
        self.tree_widget.clear()
        top_nodes = self.database.get_top_pagerank(20)

        for name, rank in top_nodes:
            node = self.database.nodes[name]
            item = QTreeWidgetItem([
                name,
                str(len(node.incoming_links)),
                str(len(node.outgoing_links)),
                str(node.total_connections()),
                str(node.word_count),
                f"{rank:.4f}",
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, node.file_path)
            item.setForeground(0, QColor("#e74c3c"))
            self.tree_widget.addTopLevelItem(item)

        self.status_label.setText("🏆 Top 20 по PageRank")

    def apply_word_filter(self, min_words: int):
        """
        Фильтрует файлы по минимальному числу слов.
        Filters files by minimum word count.
        """
        if min_words == 0:
            self.show_all_files()
            return

        self.tree_widget.clear()
        filtered = [
            (name, node)
            for name, node in self.database.nodes.items()
            if node.word_count >= min_words
        ]

        for name, node in sorted(filtered, key=lambda x: x[1].word_count, reverse=True):
            item = QTreeWidgetItem([
                name,
                str(len(node.incoming_links)),
                str(len(node.outgoing_links)),
                str(node.total_connections()),
                str(node.word_count),
                f"{node.pagerank:.4f}",
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, node.file_path)
            self.tree_widget.addTopLevelItem(item)

        self.status_label.setText(f"📝 Файлов с ≥{min_words} слов: {len(filtered)}")

    def filter_tags(self, query: str):
        """Скрывает теги, не совпадающие с запросом. / Hides tags not matching the query."""
        for i in range(self.tags_list.count()):
            item = self.tags_list.item(i)
            item.setHidden(query.lower() not in item.text().lower())

    def on_tag_selected(self, item):
        """
        Показывает файлы с выбранным тегом в правой части вкладки.
        Shows files containing the selected tag in the right pane.
        """
        self.tag_files_list.clear()
        tag = item.data(Qt.ItemDataRole.UserRole)
        self.tag_info_label.setText(f"🏷️ #{tag}")

        for file_name in self.database.find_by_tag(tag):
            node      = self.database.nodes[file_name]
            list_item = QListWidgetItem(
                f"📄 {file_name} ({node.word_count} слов, {node.total_connections()} связей)"
            )
            list_item.setData(Qt.ItemDataRole.UserRole, file_name)
            self.tag_files_list.addItem(list_item)

    # ─────────────────────────────────────────────────────────────
    # Диагностика / Diagnostics
    # ─────────────────────────────────────────────────────────────

    def check_issues(self):
        """
        Проверяет базу на битые ссылки, сироты и длинные имена.
        Checks the database for broken links, orphans, and long names.
        """
        self.issues_tree.clear()

        # ── Битые ссылки / Broken links ───────────────────────────
        broken = self.database.get_broken_links()
        if broken:
            broken_root = QTreeWidgetItem(["❌ Битые ссылки", f"{len(broken)}", ""])
            broken_root.setExpanded(True)
            self.issues_tree.addTopLevelItem(broken_root)
            for source, target in broken:
                broken_root.addChild(QTreeWidgetItem(["", f"Ссылка на '{target}'", source]))

        # ── Сироты / Orphans ───────────────────────────────────────
        orphans = self.database.get_orphans()
        if orphans:
            orphan_root = QTreeWidgetItem(["🏝️ Файлы-сироты", f"{len(orphans)}", ""])
            orphan_root.setExpanded(True)
            self.issues_tree.addTopLevelItem(orphan_root)
            for orphan in orphans[:20]:  # Первые 20 / First 20
                orphan_root.addChild(QTreeWidgetItem(["", "Нет связей", orphan]))

        # ── Длинные имена файлов / Long file names ─────────────────
        long_names = [(name, node) for name, node in self.database.nodes.items() if len(name) > 50]
        if long_names:
            long_root = QTreeWidgetItem(["📏 Длинные имена", f"{len(long_names)}", ""])
            self.issues_tree.addTopLevelItem(long_root)
            for name, node in long_names[:10]:
                long_root.addChild(QTreeWidgetItem(["", f"{len(name)} символов", name]))

        self.status_label.setText(
            f"✓ Проверка завершена: {len(broken)} битых, {len(orphans)} сирот"
        )

    def suggest_fixes(self):
        """
        Ищет возможные замены для битых ссылок по схожести имён.
        Suggests replacements for broken links based on name similarity.
        """
        broken = self.database.get_broken_links()
        if not broken:
            QMessageBox.information(self, "Битые ссылки", "Битых ссылок не найдено!")
            return

        suggestions = []
        for source, target in broken:
            target_lower = target.lower()
            # Поиск файлов с похожим именем / Find files with similar names
            similar = [
                name for name in self.database.nodes
                if target_lower in name.lower() or name.lower() in target_lower
            ]
            if similar:
                suggestions.append(
                    f"<b>{source}</b> → <i>{target}</i><br>Возможно: {', '.join(similar[:3])}"
                )

        if suggestions:
            html = "<h3>🔧 Предложения:</h3><ul>"
            html += "".join(f"<li>{s}</li>" for s in suggestions[:10])
            html += "</ul>"
            self.preview.setHtml(html)
            self.right_panel.setCurrentIndex(1)

    # ─────────────────────────────────────────────────────────────
    # Аналитические отчёты / Analytics reports
    # ─────────────────────────────────────────────────────────────

    def show_general_stats(self):
        """Общая статистика базы знаний. / General knowledge-base statistics."""
        stats = self.database.get_stats()

        html = f"""
        <div style="font-family: sans-serif; padding: 20px; line-height: 1.6;">
            <h2>📊 Общая статистика</h2>

            <h3>📚 Содержимое</h3>
            <ul>
                <li><b>Всего файлов:</b> {stats['total_files']}</li>
                <li><b>Всего слов:</b> {stats['total_words']:,}</li>
                <li><b>Среднее слов:</b> {stats['average_words']:.0f}</li>
            </ul>

            <h3>🔗 Связи</h3>
            <ul>
                <li><b>Всего ссылок:</b> {stats['total_links']}</li>
                <li><b>Среднее связей:</b> {stats['average_connections']:.2f}</li>
                <li><b>Битых:</b> {stats['broken_links']}</li>
            </ul>

            <h3>🏷️ Теги</h3>
            <ul>
                <li><b>Уникальных:</b> {stats['total_tags']}</li>
                <li><b>Файлов без тегов:</b>
                    {sum(1 for n in self.database.nodes.values() if not n.tags)}</li>
            </ul>

            <h3>⚠️ Проблемы</h3>
            <ul>
                <li><b>Файлов-сирот:</b> {stats['orphans']}</li>
                <li><b>Битых ссылок:</b> {stats['broken_links']}</li>
            </ul>

            <h3>⏱️ Производительность</h3>
            <ul>
                <li><b>Время сканирования:</b> {stats['scan_duration']:.2f} сек</li>
                <li><b>Последнее обновление:</b>
                    {stats['last_scan'].strftime('%Y-%m-%d %H:%M:%S') if stats['last_scan'] else '—'}</li>
            </ul>
        </div>
        """
        self.analytics_view.setHtml(html)

    def show_network_analysis(self):
        """Сетевой анализ: топ PageRank и хабы. / Network analysis: top PageRank and hubs."""
        top_rank = self.database.get_top_pagerank(10)
        hubs     = self.database.get_hubs(3)

        html = "<div style='font-family:sans-serif;padding:20px;line-height:1.6;'>"
        html += "<h2>🕸️ Сетевой анализ</h2>"
        html += "<h3>🏆 Top 10 по PageRank</h3><ol>"
        for name, rank in top_rank:
            node  = self.database.nodes[name]
            html += f"<li><b>{name}</b> (PR: {rank:.4f}, связей: {node.total_connections()})</li>"
        html += "</ol><h3>🌟 Главные хабы</h3><ol>"
        for name, count in hubs[:10]:
            html += f"<li><b>{name}</b> ({count} связей)</li>"
        html += "</ol></div>"
        self.analytics_view.setHtml(html)

    def show_timeline_analysis(self):
        """
        Временной анализ: активность по месяцам (по дате изменения файла).
        Timeline analysis: activity per month (by file modification date).
        """
        by_date: Dict[str, List[str]] = defaultdict(list)
        for name, node in self.database.nodes.items():
            if node.modified_date:
                by_date[node.modified_date.strftime('%Y-%m')].append(name)

        max_files = max((len(f) for f in by_date.values()), default=1)

        html = """
        <div style="font-family:sans-serif;padding:20px;">
            <h2>📅 Временная шкала</h2>
            <table style="width:100%;border-collapse:collapse;">
                <tr style="background:#34495e;color:white;">
                    <th style="padding:8px;">Месяц</th>
                    <th style="padding:8px;">Файлов</th>
                    <th style="padding:8px;">График</th>
                </tr>
        """
        for date_key in sorted(by_date, reverse=True)[:12]:
            count     = len(by_date[date_key])
            bar_width = int((count / max_files) * 200)
            html += f"""
                <tr>
                    <td style="padding:8px;border:1px solid #ddd;">{date_key}</td>
                    <td style="padding:8px;border:1px solid #ddd;">{count}</td>
                    <td style="padding:8px;border:1px solid #ddd;">
                        <div style="background:#3498db;width:{bar_width}px;height:20px;"></div>
                    </td>
                </tr>
            """
        html += "</table></div>"
        self.analytics_view.setHtml(html)

    def export_data(self):
        """
        Диалог экспорта данных графа в JSON, CSV или GraphML.
        Export dialog for graph data: JSON, CSV, or GraphML.
        """
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт данных графа",
            "", "JSON (*.json);;CSV (*.csv);;GraphML (*.graphml)"
        )
        if not file_path:
            return

        try:
            if file_path.endswith('.json'):
                data = self.database.export_graph_data('vis')
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)

            elif file_path.endswith('.csv'):
                import csv
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Source', 'Target', 'Type'])
                    for name, node in self.database.nodes.items():
                        for target in node.outgoing_links:
                            writer.writerow([name, target, 'link'])

            elif file_path.endswith('.graphml'):
                self._export_graphml(file_path)

            QMessageBox.information(self, "Экспорт", f"Данные экспортированы:\n{file_path}")

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка экспорта: {e}")

    def _export_graphml(self, file_path: str):
        """
        Экспортирует граф в формат GraphML.
        Exports the graph in GraphML format.
        """
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
            f.write('<graphml xmlns="http://graphml.graphdrawing.org/xmlns">\n')
            f.write('  <graph id="G" edgedefault="directed">\n')

            # ── Узлы / Nodes ───────────────────────────────────────
            for name, node in self.database.nodes.items():
                f.write(f'    <node id="{name}">\n')
                f.write(f'      <data key="label">{name}</data>\n')
                f.write(f'      <data key="pagerank">{node.pagerank}</data>\n')
                f.write('    </node>\n')

            # ── Рёбра / Edges ──────────────────────────────────────
            edge_id = 0
            for name, node in self.database.nodes.items():
                for target in node.outgoing_links:
                    if target in self.database.nodes:
                        f.write(f'    <edge id="e{edge_id}" source="{name}" target="{target}"/>\n')
                        edge_id += 1

            f.write('  </graph>\n')
            f.write('</graphml>\n')

    # ─────────────────────────────────────────────────────────────
    # Обработчики событий / Event handlers
    # ─────────────────────────────────────────────────────────────

    def on_tree_item_clicked(self, item, column):
        """Двойной клик по дереву — открывает файл. / Double-click on tree item — opens file."""
        file_path = item.data(0, Qt.ItemDataRole.UserRole)
        if file_path and os.path.exists(file_path):
            self.file_opened.emit(file_path)

    def on_issue_clicked(self, item, column):
        """Клик по проблеме — открывает связанный файл. / Click on issue — opens the related file."""
        file_name = item.text(2)
        if file_name and file_name in self.database.nodes:
            self.file_opened.emit(self.database.nodes[file_name].file_path)

    def open_selected_file(self, item):
        """Открывает файл из списка ссылок. / Opens a file from the link list."""
        file_name = item.data(Qt.ItemDataRole.UserRole)
        if file_name and file_name in self.database.nodes:
            self.file_opened.emit(self.database.nodes[file_name].file_path)

    def on_link_clicked(self, url):
        """Клик по ссылке в превью — открывает заметку. / Preview link click — opens the note."""
        file_name = url.toString()
        if file_name in self.database.nodes:
            self.file_opened.emit(self.database.nodes[file_name].file_path)

    def show_link_context_menu(self, position):
        """
        Контекстное меню для списков входящих/исходящих ссылок.
        Context menu for the incoming/outgoing link lists.
        """
        sender = self.sender()
        item   = sender.itemAt(position)

        if not item or not item.data(Qt.ItemDataRole.UserRole):
            return

        menu         = QMenu(self)
        action_open  = menu.addAction("📂 Открыть")
        action_copy  = menu.addAction("📋 Копировать имя")
        menu.addSeparator()
        action_graph = menu.addAction("🕸️ Показать в графе")

        action = menu.exec(sender.mapToGlobal(position))

        if action == action_open:
            self.open_selected_file(item)
        elif action == action_copy:
            QApplication.clipboard().setText(item.data(Qt.ItemDataRole.UserRole))
        elif action == action_graph:
            self.highlight_in_graph(item.data(Qt.ItemDataRole.UserRole))

    def show_tree_context_menu(self, position):
        """
        Контекстное меню для дерева обзора файлов.
        Context menu for the file overview tree.
        """
        item = self.tree_widget.itemAt(position)
        if not item:
            return

        menu             = QMenu(self)
        action_open      = menu.addAction("📂 Открыть")
        action_backlinks = menu.addAction("⬅️ Показать обратные ссылки")
        action_outgoing  = menu.addAction("➡️ Показать исходящие")
        menu.addSeparator()
        action_copy_path = menu.addAction("📋 Копировать путь")

        action    = menu.exec(self.tree_widget.mapToGlobal(position))
        file_path = item.data(0, Qt.ItemDataRole.UserRole)

        if action == action_open:
            self.file_opened.emit(file_path)
        elif action == action_copy_path:
            QApplication.clipboard().setText(file_path)
        elif action in (action_backlinks, action_outgoing):
            # Переключаем на вкладку текущего файла / Switch to current-file tab
            self.current_file = file_path
            self.update_current_file_tab()
            self.tabs.setCurrentIndex(0)

    def highlight_in_graph(self, node_name: str):
        """
        Подсвечивает и фокусирует узел в интерактивном графе.
        Highlights and focuses a node in the interactive graph.
        """
        self.right_panel.setCurrentIndex(0)
        self.btn_graph.setChecked(True)

        js_code = f"""
        if (typeof network !== 'undefined') {{
            network.selectNodes(['{node_name}']);
            network.focus('{node_name}', {{ scale: 1.5, animation: true }});
        }}
        """
        self.graph_view.page().runJavaScript(js_code)

    def show_help(self):
        """Показывает справку по возможностям панели. / Shows the panel feature reference."""
        help_html = """
        <div style="font-family:sans-serif;padding:20px;">
            <h2>❓ Справка</h2>

            <h3>🎯 Основные возможности</h3>
            <ul>
                <li><b>Интерактивный граф</b> — визуализация связей между заметками</li>
                <li><b>Обратные ссылки</b> — кто ссылается на текущий файл</li>
                <li><b>Поиск по тегам</b> — фильтрация по меткам</li>
                <li><b>Аналитика</b> — статистика и метрики важности</li>
                <li><b>Проблемы</b> — битые ссылки и файлы-сироты</li>
            </ul>

            <h3>🔍 Метрики</h3>
            <ul>
                <li><b>PageRank</b> — важность заметки в сети</li>
                <li><b>Входящие</b> — сколько заметок ссылаются на эту</li>
                <li><b>Исходящие</b> — на сколько заметок ссылается эта</li>
                <li><b>Хабы</b> — заметки с большим числом связей</li>
                <li><b>Сироты</b> — заметки без связей</li>
            </ul>

            <h3>⌨️ Горячие клавиши</h3>
            <ul>
                <li><b>Двойной клик</b> — открыть заметку</li>
                <li><b>ПКМ</b> — контекстное меню</li>
                <li><b>Поиск</b> — умный поиск по имени, тегам, алиасам</li>
            </ul>
        </div>
        """
        self.preview.setHtml(help_html)
        self.right_panel.setCurrentIndex(1)

    # ─────────────────────────────────────────────────────────────
    # Генерация HTML для графа / Graph HTML generation
    # ─────────────────────────────────────────────────────────────

    def get_loading_html(self) -> str:
        """HTML-заглушка при загрузке графа. / Placeholder HTML while the graph is loading."""
        return """
        <html><body style="display:flex;align-items:center;justify-content:center;
                           height:100vh;margin:0;font-family:sans-serif;">
            <div style="text-align:center;">
                <h2>🕸️ Загрузка графа...</h2>
                <p>Пожалуйста, подождите</p>
            </div>
        </body></html>
        """

    def generate_graph_html(self, graph_data: Dict) -> str:
        """
        Генерирует полный HTML для интерактивного vis.js-графа с учётом настроек.
        Generates full HTML for the interactive vis.js graph using current settings.
        """
        nodes_json = json.dumps(graph_data['nodes'])
        edges_json = json.dumps(graph_data['edges'])
        settings   = self.graph_settings

        # ── Цвета из палитры активной темы ────────────────────────
        gc = _get_bl_theme(self.current_theme)['graph']
        bg_color          = gc['bg']
        node_font_color   = gc['node_font']
        node_stroke_color = gc['node_stroke']
        panel_bg          = gc['panel_bg']
        panel_text        = gc['panel_text']
        panel_border      = gc['panel_border']

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <script src="https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/vis-network.min.js"></script>
            <style>
                body      {{ margin:0; padding:0; overflow:hidden; font-family:sans-serif;
                             background-color:{bg_color}; }}
                #mynetwork {{ width:100vw; height:100vh; }}
                #info {{
                    position:absolute; top:10px; right:10px;
                    background:{panel_bg}; backdrop-filter:blur(5px);
                    padding:15px; border-radius:8px;
                    box-shadow:0 2px 10px rgba(0,0,0,0.2);
                    max-width:300px; font-size:13px;
                    border:1px solid {panel_border}; z-index:10;
                    color:{panel_text};
                }}
                #controls {{
                    position:absolute; top:10px; left:10px;
                    background:{panel_bg}; backdrop-filter:blur(5px);
                    padding:10px; border-radius:8px;
                    box-shadow:0 2px 10px rgba(0,0,0,0.2);
                    border:1px solid {panel_border}; z-index:10;
                }}
                button {{
                    margin:3px; padding:8px 12px;
                    border:none; border-radius:4px;
                    background:#3498db; color:white;
                    cursor:pointer; font-size:12px;
                    transition:background 0.2s;
                }}
                button:hover {{ background:#2980b9; }}
            </style>
        </head>
        <body>
            <div id="mynetwork"></div>

            <div id="controls">
                <button onclick="network.fit()">🔍 Показать всё</button>
                <button onclick="savePositions()">💾 Сохранить</button>
            </div>

            <div id="info" style="display:none;">
                <h3 id="nodeTitle">Выберите узел</h3>
                <p id="nodeDetails"></p>
            </div>

            <script>
                const nodes = new vis.DataSet({nodes_json});
                const edges = new vis.DataSet({edges_json});

                const container = document.getElementById('mynetwork');
                const data      = {{ nodes, edges }};

                const options = {{
                    nodes: {{
                        shape: 'dot',
                        font: {{
                            size:        {settings['label_size']},
                            color:       '{node_font_color}',
                            strokeWidth: 4,
                            strokeColor: '{node_stroke_color}'
                        }},
                        borderWidth: 2,
                        shadow:      {{ enabled: true, color: 'rgba(0,0,0,0.15)' }},
                        scaling: {{
                            min: {settings['node_size_base']},
                            max: {settings['node_size_base'] * 3},
                            label: {{ enabled: {str(settings['show_labels']).lower()} }}
                        }}
                    }},
                    edges: {{
                        width:  2,
                        color:  {f"{{ inherit: 'both', opacity: 0.6 }}" if settings['edge_gradient'] else "'#999999'"},
                        arrows: {{ to: {{ enabled: {str(settings['show_arrows']).lower()}, scaleFactor: 0.4 }} }},
                        smooth: {{
                            enabled:   true,
                            type:      '{settings['edge_smooth_type']}',
                            roundness: {settings['edge_roundness']}
                        }}
                    }},
                    physics: {{
                        enabled: {str(settings['physics_enabled']).lower()},
                        solver:  '{settings['physics_solver']}',
                        forceAtlas2Based: {{
                            gravitationalConstant: {settings['gravitational_constant']},
                            centralGravity:        {settings['central_gravity']},
                            springLength:          {settings['spring_length']},
                            springConstant:        {settings['spring_constant']},
                            damping:               {settings['damping']},
                            avoidOverlap:          1
                        }},
                        stabilization: {{
                            enabled:        true,
                            iterations:     {settings['stabilization_iterations']},
                            updateInterval: 25
                        }},
                        minVelocity:       0.05,
                        adaptiveTimestep:  true
                    }},
                    interaction: {{
                        hover:             true,
                        tooltipDelay:      100,
                        navigationButtons: true,
                        keyboard:          true
                    }}
                }};

                const network = new vis.Network(container, data, options);

                // ── Клик по узлу: подсветка соседей и инфо-панель / Node click: highlight neighbors + info
                network.on('click', function(params) {{
                    if (params.nodes.length > 0) {{
                        const nodeId  = params.nodes[0];
                        const node    = nodes.get(nodeId);
                        const connected = network.getConnectedNodes(nodeId);

                        document.getElementById('info').style.display     = 'block';
                        document.getElementById('nodeTitle').textContent   = node.label;
                        document.getElementById('nodeDetails').innerHTML   = node.title || 'Нет данных';

                        network.selectNodes([nodeId, ...connected]);
                    }} else {{
                        document.getElementById('info').style.display = 'none';
                    }}
                }});

                // ── Двойной клик — открыть файл / Double-click — open file
                network.on('doubleClick', function(params) {{
                    if (params.nodes.length > 0) {{
                        console.log('Open file:', params.nodes[0]);
                    }}
                }});

                function savePositions() {{
                    const positions = network.getPositions();
                    console.log('Positions:', positions);
                    alert('Позиции выведены в консоль');
                }}

                network.on('stabilizationIterationsDone', function() {{
                    console.log('Граф стабилизирован / Graph stabilized');
                }});
            </script>
        </body>
        </html>
        """