# obi-vise

`obi-vise` = `one big vibe script` + `obi-wan`.

Идея: не "читать чат-логи, пока не надоест", а сделать локальный поисковик по истории Codex-чатов, который помогает быстро находить уже обсужденные решения, ошибки и контекст.

## 1. Цель

Сделать CLI-инструмент, который:

- индексирует чаты Codex из локального `state_5.sqlite` и `rollout jsonl`
- режет их на удобные для поиска фрагменты
- ищет по тексту и метаданным
- показывает не весь чат, а релевантный кусок с кратким контекстом

Ключевой сценарий:

> "Я помню, что уже обсуждал это раньше. Найди мне тот кусок, где было решение или похожая проблема."

## 2. Что это не должно быть

Не надо делать:

- еще один дампер полного чата
- web app ради web app
- "AI-платформу" с десятком сервисов
- тяжелую систему с vector db в v1

`v1` должен быть простым, локальным и понятным.

## 3. Product Idea

Текущий `coderead.py` мыслит чатами:

- покажи список чатов
- выбери чат
- вывали его целиком

Новая версия должна мыслить найденными фрагментами:

- найди релевантные куски
- объясни, почему они найдены
- покажи короткий snippet
- раскрой контекст только по запросу

Главный объект системы:

- не `Thread`
- а `Chunk`

## 4. Основные сущности

### Thread

Метаданные треда из Codex DB.

Поля:

- `id`
- `session_path`
- `created_at`
- `updated_at`
- `cwd`
- `title`
- `git_branch`
- `git_sha`
- `first_user_message`

### Message

Нормализованное сообщение из `rollout jsonl`.

Поля:

- `thread_id`
- `ordinal`
- `timestamp`
- `role` (`user` / `assistant`)
- `text`

### Chunk

Поисковая единица, состоящая из 1 или нескольких сообщений.

Поля:

- `id`
- `thread_id`
- `start_ordinal`
- `end_ordinal`
- `created_at`
- `cwd`
- `roles`
- `text`
- `summary_hint` optional

### SearchResult

Результат поиска, который возвращает engine.

Поля:

- `chunk_id`
- `thread_id`
- `score`
- `reason`
- `snippet`
- `cwd`
- `timestamp`

## 5. Архитектура

Система делится на 4 слоя.

### A. Sources

Задача: читать внешний мир.

Модули:

- `sources/codex_state.py`
- `sources/session_log.py`

Что делают:

- читают `state_5.sqlite`
- читают `rollout jsonl`
- возвращают сырые данные или нормализованные записи

Чего не делают:

- не ранжируют
- не форматируют CLI-вывод
- не знают про ANSI/colors

### B. Domain

Задача: описать внутреннюю модель.

Модули:

- `models.py`

Что там:

- `Thread`
- `Message`
- `Chunk`
- `SearchResult`

Это слой, который должен быть понятен без знания sqlite и FTS.

### C. Index/Search

Задача: превратить историю чатов в полезный retrieval engine.

Модули:

- `indexing/schema.py`
- `indexing/builder.py`
- `indexing/chunking.py`
- `search/query_parser.py`
- `search/engine.py`
- `search/ranking.py`

Что делают:

- создают локальный индекс
- разбивают сообщения на chunks
- строят FTS
- выполняют поиск
- считают score

### D. CLI/UI

Задача: дать удобный интерфейс.

Модули:

- `cli.py`
- `commands/index_cmd.py`
- `commands/search_cmd.py`
- `commands/show_cmd.py`
- `commands/threads_cmd.py`
- `render.py`

Что делают:

- парсят args
- вызывают engine
- показывают результаты в терминале

## 6. Предлагаемая структура проекта

```text
obi-vise/
  README.md

  coderead/
    __init__.py
    cli.py
    config.py
    models.py
    render.py

    sources/
      codex_state.py
      session_log.py

    indexing/
      schema.py
      builder.py
      chunking.py

    search/
      query_parser.py
      engine.py
      ranking.py

    commands/
      index_cmd.py
      search_cmd.py
      show_cmd.py
      threads_cmd.py
```

## 7. Хранилище

Для `v1` достаточно SQLite.

Почему:

- уже есть в стандартной библиотеке
- легко распространять
- удобно делать FTS5
- не нужен отдельный сервис

### Таблицы

#### `threads`

Локальная копия нужных метаданных тредов.

Поля примерно такие:

- `id text primary key`
- `session_path text not null`
- `created_at integer not null`
- `updated_at integer`
- `cwd text`
- `title text`
- `git_branch text`
- `git_sha text`
- `first_user_message text`

#### `messages`

Нормализованные сообщения.

- `id integer primary key`
- `thread_id text not null`
- `ordinal integer not null`
- `timestamp text`
- `role text not null`
- `text text not null`

#### `chunks`

Поисковые куски.

- `id integer primary key`
- `thread_id text not null`
- `start_ordinal integer not null`
- `end_ordinal integer not null`
- `created_at integer`
- `cwd text`
- `roles text`
- `text text not null`

#### `chunks_fts`

FTS5-таблица по `chunks.text` плюс полезным метаданным.

Например:

- `text`
- `cwd`
- `thread_id`
- `roles`

#### `index_meta`

Техническая таблица.

- версия индекса
- последний rebuild
- источник данных

## 8. Chunking strategy

Это ключевое место.

Если искать по целому чату, результат слишком шумный.

Для `v1` предлагаю 2 стратегии, но реализовать сначала одну:

### Вариант A. One message = one chunk

Плюсы:

- очень просто
- легко дебажить
- точные попадания

Минусы:

- часто мало контекста

### Вариант B. Sliding window

Например 3 сообщения на chunk, со сдвигом 1.

Пример:

- `msg1 msg2 msg3`
- `msg2 msg3 msg4`
- `msg3 msg4 msg5`

Плюсы:

- лучше контекст
- лучше retrieval для диалоговых обсуждений

Минусы:

- больше индекс
- возможны дубликаты

Для `v1` я бы начал с `one message = one chunk`, а потом добавил `window`.

## 9. Поиск

### Виды поиска

Для `v1`:

- `exact`
- `fts`
- фильтры по метаданным

Для `v2`:

- `fuzzy`
- semantic search

### Почему FTS first

Это уже даст большой прирост по сравнению с ручным просмотром:

- быстро
- достаточно точно
- локально
- без внешних зависимостей

## 10. Ranking

Скоринг не должен быть "магическим". Он должен быть читаемым.

Идея: финальный score складывается из нескольких вкладов.

### Базовые сигналы

- `fts_score`
- bonus за совпадение `cwd`
- bonus за свежесть
- bonus за совпадение `role`
- bonus за точное совпадение substring
- bonus за совпадение имени файла / термина ошибки

### Пример reasoning

Результат должен уметь объяснять себя:

- `exact phrase + cwd boost`
- `strong FTS match + recent thread`
- `assistant answer mentioning ffmpeg`

То есть в выдаче нужен не только score, но и `reason`.

## 11. CLI

### `coderead index`

Строит или обновляет индекс.

Флаги:

- `--db`
- `--index-db`
- `--rebuild`
- `--limit`

### `coderead search <query>`

Главная команда.

Флаги:

- `--cwd`
- `--role user|assistant`
- `--since 7d`
- `--limit 20`
- `--thread <id>`
- `--json`

### `coderead show <chunk-id>`

Показывает chunk с соседними сообщениями.

Флаги:

- `--context 2`
- `--thread`

### `coderead threads`

Вспомогательный обзор тредов.

Флаги:

- `--cwd`
- `--since`
- `--limit`

## 12. UX принципы

1. Главная команда это `search`, а не `browse`.
2. На экран сначала идет краткий ответ, а не простыня.
3. У каждого результата есть понятная причина, почему он наверху.
4. Полный контекст раскрывается отдельно через `show`.
5. Красота вывода не должна ломать читаемость.

## 13. Внешний вид в терминале

Идея не в "богатом TUI", а в хорошем CLI-output.

Что стоит сделать:

- умеренные ANSI colors
- жирный заголовок результата
- приглушенные метаданные
- подсветка совпавших слов
- аккуратный snippet в 2-4 строки

Чего не делать:

- псевдо-dashboard на полтерминала
- перегруженные рамочки
- слишком агрессивную раскраску

## 14. MVP

### Этап 1. Indexing

Сделать:

- чтение `threads` из Codex sqlite
- чтение `rollout jsonl`
- нормализацию `Message`
- запись в локальный index db
- FTS5 по chunks

На выходе:

- локальный индекс строится и обновляется

### Этап 2. Search

Сделать:

- `search` command
- фильтры `cwd/date/role`
- snippets
- simple ranking
- reasons

На выходе:

- можно быстро находить релевантные куски

### Этап 3. Show

Сделать:

- `show <chunk-id>`
- контекст вокруг найденного фрагмента
- переход к thread metadata

На выходе:

- результат можно раскрыть до нужного объема

## 15. V2 ideas

Если `v1` окажется реально полезным, потом можно добавить:

- semantic search на embeddings
- clustering похожих результатов
- dedup схожих chunks
- saved searches
- `related` command для поиска похожего на выбранный chunk
- контекстный boost от текущего repo / cwd

## 16. Open Questions

Перед реализацией надо утрясти:

1. Где хранить index db по умолчанию?
2. Хотим ли incremental indexing или сперва rebuild-only?
3. В `v1` chunk = одно сообщение или sliding window?
4. Нужен ли сразу `--json` output?
5. Делать ли отдельную команду `related` уже в первой версии?
6. Оставляем ли legacy-режим "показать весь чат" ради совместимости?

## 17. Pragmatic Recommendation

Я бы делал так:

1. Сначала `v1` без embeddings.
2. Без web UI.
3. Без TUI.
4. Только SQLite + FTS5 + хороший CLI.
5. Главный сценарий: `index -> search -> show`.

Это даст наилучшее соотношение:

- пользы
- простоты
- понятности кода
- скорости реализации

## 18. Самая короткая формулировка

`obi-vise` должен быть не "просмотрщиком логов", а "локальной памятью с нормальным retrieval".
