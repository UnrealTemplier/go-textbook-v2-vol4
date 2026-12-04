#!/usr/bin/env python3
"""
book/tools/generate_diagrams.py
Генерация 40 точных технических SVG-схем Тома 4 в едином стиле инженерного чертежа
(1040×460, светлый фон #fcfaf5, тёмный контур #1e293b, акценты #0369a1 и #c2410c,
invert_dark = true, license = "own") и обновление соответствующих media/credits.toml.
"""

import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from book.tools.commons_fetch import credits_block, write_credits  # noqa: E402
from engine.media import load_credits  # noqa: E402


def wrap_svg(w: int, h: int, title: str, subtitle: str, body: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#e2e8f0" stroke-width="0.7"/>
    </pattern>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#1e293b"/>
    </marker>
    <marker id="arrowBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0369a1"/>
    </marker>
    <marker id="arrowOrange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#c2410c"/>
    </marker>
  </defs>
  <style>
    .bg {{ fill: #fcfaf5; }}
    .frame {{ fill: none; stroke: #1e293b; stroke-width: 2; }}
    .box {{ fill: #ffffff; stroke: #1e293b; stroke-width: 1.8; }}
    .box-accent {{ fill: #f0f9ff; stroke: #0369a1; stroke-width: 2; }}
    .box-warm {{ fill: #fff7ed; stroke: #c2410c; stroke-width: 2; }}
    .box-dark {{ fill: #f1f5f9; stroke: #334155; stroke-width: 1.8; }}
    .line {{ fill: none; stroke: #1e293b; stroke-width: 2; }}
    .line-blue {{ fill: none; stroke: #0369a1; stroke-width: 2.2; }}
    .line-orange {{ fill: none; stroke: #c2410c; stroke-width: 2.2; }}
    .line-dash {{ fill: none; stroke: #64748b; stroke-width: 1.6; stroke-dasharray: 6 4; }}
    .h1 {{ font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 17px; font-weight: 700; fill: #0f172a; }}
    .sub {{ font-family: "Inter", "IBM Plex Sans", sans-serif; font-size: 12.5px; fill: #334155; }}
    .mono {{ font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 13px; fill: #0f172a; }}
    .mono-sm {{ font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 11.5px; fill: #334155; }}
    .mono-bold {{ font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 13.5px; font-weight: 700; fill: #0f172a; }}
    .mono-blue {{ font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 13.5px; font-weight: 700; fill: #0369a1; }}
    .mono-orange {{ font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 13.5px; font-weight: 700; fill: #c2410c; }}
    .label {{ font-family: "Inter", "IBM Plex Sans", sans-serif; font-size: 12px; fill: #475569; }}
  </style>
  <rect width="{w}" height="{h}" class="bg"/>
  <rect x="16" y="16" width="{w - 32}" height="{h - 32}" fill="url(#grid)"/>
  <rect x="16" y="16" width="{w - 32}" height="{h - 32}" class="frame"/>
  <rect x="16" y="16" width="{w - 32}" height="58" fill="#f8fafc" stroke="#1e293b" stroke-width="1.6"/>
  <rect x="16" y="16" width="8" height="58" fill="#0369a1"/>
  <text x="38" y="42" class="h1">{title}</text>
  <text x="38" y="63" class="sub">{subtitle}</text>
{body}
</svg>
'''


M1 = "sources/1. Природа распределённых систем, время и CAP_PACELC"
M2 = "sources/2. Консенсус — Raft, Paxos, кворумные блокировки и выбор лидера"
M3 = "sources/3. Модели согласованности, кворумы, Vector Clocks и CRDT"
M4 = "sources/4. Отказоустойчивость, Chaos Engineering и динамика распределённых сервисов"
M5 = "sources/5. Криптография Go, TLS_1_3, mTLS, аутентификация и авторизация"
M6 = "sources/6. AppSec — уязвимости, защита API, секреты и Supply Chain"
M7 = "sources/7. Observability — метрики Prometheus, SLO, логирование и OpenTelemetry"
M8 = "sources/8. Алертинг, отладка распределённых систем, инциденты и постмортемы"
M9 = "sources/9. Linux в продакшене, Nginx, Envoy и контейнеризация Docker"
M10 = "sources/10. Kubernetes, Service Mesh, деплой и финал RaftKV"

DIAGRAMS = [
    # --- МОДУЛЬ 1 ---
    {
        "dir": M1, "filename": "partial-failure-vs-crash.svg",
        "title": "НЕРАЗЛИЧИМОСТЬ СБОЕВ В АСИНХРОННОЙ СЕТИ (PARTIAL FAILURE)",
        "subtitle": "Почему отправитель по таймауту не может отличить упавший узел от медленного канала или потерянного ACK",
        "caption": "Четыре исхода одного сетевого запроса: таймаут на клиенте одинаков при потере запроса, зависании GC и потере ответа",
        "alt": "Схема четырёх сценариев сетевого запроса и неразличимости таймаутов в распределённой системе",
        "body": '''
  <rect x="42" y="100" width="220" height="315" rx="6" class="box-accent"/>
  <text x="152" y="130" text-anchor="middle" class="mono-blue">Отправитель (Client)</text>
  <rect x="64" y="155" width="176" height="60" rx="4" class="box"/>
  <text x="152" y="182" text-anchor="middle" class="mono-bold">Put("k", "v")</text>
  <text x="152" y="202" text-anchor="middle" class="label">Старт таймера 500 мс</text>
  <rect x="64" y="255" width="176" height="130" rx="4" class="box-warm"/>
  <text x="152" y="285" text-anchor="middle" class="mono-orange">DeadlineExceeded</text>
  <text x="152" y="310" text-anchor="middle" class="label">Состояние на сервере</text>
  <text x="152" y="328" text-anchor="middle" class="label">НЕИЗВЕСТНО:</text>
  <text x="152" y="348" text-anchor="middle" class="mono-sm">записано или нет?</text>

  <rect x="320" y="100" width="675" height="70" rx="4" class="box"/>
  <text x="340" y="128" class="mono-bold">1. Пакет потерян по дороге (Packet Drop)</text>
  <text x="340" y="150" class="label">Сервер запрос не получил → состояние не изменилось</text>
  <line x1="262" y1="135" x2="315" y2="135" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="320" y="182" width="675" height="70" rx="4" class="box"/>
  <text x="340" y="210" class="mono-bold">2. Узел упал ДО записи (Crash Before Commit)</text>
  <text x="340" y="232" class="label">Процесс получил SIGKILL до fsync → состояние не изменилось</text>
  <line x1="262" y1="217" x2="315" y2="217" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="320" y="264" width="675" height="70" rx="4" class="box-warm"/>
  <text x="340" y="292" class="mono-orange">3. Пауза GC / диска (Slow Node)</text>
  <text x="340" y="314" class="label">Запрос отработал через 620 мс — клиент уже вышел по таймауту!</text>
  <line x1="262" y1="299" x2="315" y2="299" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="320" y="346" width="675" height="70" rx="4" class="box-warm"/>
  <text x="340" y="374" class="mono-orange">4. Упал ответ (Lost ACK after Commit)</text>
  <text x="340" y="396" class="label">Данные сохранены, но ответ потерялся → слепой повтор даст дубль!</text>
  <line x1="262" y1="381" x2="315" y2="381" class="line-blue" marker-end="url(#arrowBlue)"/>
'''
    },
    {
        "dir": M1, "filename": "tail-latency-fanout.svg",
        "title": "УСИЛЕНИЕ ХВОСТОВЫХ ЗАДЕРЖЕК (TAIL AT SCALE) И HEDGED REQUESTS",
        "subtitle": "Вероятность словить медленный p99 хотя бы на одном из N параллельных подзапросов: 1 - 0.99^N",
        "caption": "Рост вероятности задержки при веерных вызовах (fan-out) и сокращение хвоста с помощью отложенного страховочного запроса",
        "alt": "Диаграмма усиления хвостовых задержек при веерных запросах и схема Hedged Requests",
        "body": '''
  <rect x="42" y="100" width="465" height="320" rx="6" class="box"/>
  <text x="274" y="130" text-anchor="middle" class="mono-bold">Веерное усиление p99 (1 - 0.99^N)</text>
  <rect x="70" y="160" width="90" height="28" class="box-accent"/><text x="172" y="179" class="mono-sm">N = 1 → 1.0% медленных</text>
  <rect x="70" y="204" width="135" height="28" class="box-accent"/><text x="217" y="223" class="mono-sm">N = 10 → 9.6% медленных</text>
  <rect x="70" y="248" width="215" height="28" class="box-warm"/><text x="297" y="267" class="mono-orange">N = 50 → 39.5% (почти каждый 2-й!)</text>
  <rect x="70" y="292" width="320" height="28" class="box-warm"/><text x="398" y="311" class="mono-orange">N = 100 → 63.4%</text>
  <text x="70" y="362" class="label">Если клиент ждёт самый медленный шард из 100,</text>
  <text x="70" y="382" class="label">бывшая p99-аномалия превращается в медиану p50.</text>

  <rect x="532" y="100" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="130" text-anchor="middle" class="mono-blue">Страховочные запросы (Hedged Requests)</text>
  <rect x="560" y="156" width="410" height="72" rx="4" class="box"/>
  <text x="578" y="182" class="mono-bold">t = 0 мс: Запрос #1 → Replica A</text>
  <text x="578" y="204" class="label">Реплика A ушла в GC-паузу (ответит через 180 мс)</text>

  <rect x="560" y="244" width="410" height="72" rx="4" class="box-warm"/>
  <text x="578" y="270" class="mono-orange">t = p95 (15 мс): Запрос #2 → Replica B</text>
  <text x="578" y="292" class="label">Replica B отвечает за 4 мс → клиент счастлив в t = 19 мс</text>

  <rect x="560" y="330" width="410" height="68" rx="4" class="box-dark"/>
  <text x="578" y="356" class="mono-bold">Цена защиты: +5% лишних запросов</text>
  <text x="578" y="376" class="label">Взрывает нагрузку при перегрузе без Circuit Breaker</text>
'''
    },
    {
        "dir": M1, "filename": "hlc-hybrid-clock-layout.svg",
        "title": "ГИБРИДНЫЕ ЛОГИЧЕСКИЕ ЧАСЫ (HLC) ПРИ ОТКАТЕ NTP",
        "subtitle": "Как HLC объединяет физическое время (WallMS) и счётчик Лэмпорта (Logical) в project/step01/netsim.go",
        "caption": "Эволюция метки HLC на узле A при получении сообщения с опережающей меткой узла B и локальном откате NTP",
        "alt": "Схема работы Hybrid Logical Clock при дрейфе и откате физических часов NTP",
        "body": '''
  <rect x="42" y="102" width="956" height="92" rx="6" class="box-dark"/>
  <text x="520" y="130" text-anchor="middle" class="mono-bold">Структура метки step01.Timestamp</text>
  <rect x="85" y="146" width="290" height="36" class="box-accent"/><text x="230" y="169" text-anchor="middle" class="mono-blue">WallMS int64 (48–64 бит)</text>
  <rect x="385" y="146" width="270" height="36" class="box-warm"/><text x="520" y="169" text-anchor="middle" class="mono-orange">Logical uint32 (счётчик)</text>
  <rect x="665" y="146" width="290" height="36" class="box"/><text x="810" y="169" text-anchor="middle" class="mono-bold">NodeID string (tie-breaker)</text>

  <rect x="42" y="216" width="290" height="196" rx="6" class="box"/>
  <text x="187" y="246" text-anchor="middle" class="mono-bold">1. Узел B (часы вперёд)</text>
  <text x="64" y="280" class="mono-sm">pt_B = 1250 мс</text>
  <text x="64" y="304" class="mono-blue">remote = (1250, 0, "B")</text>
  <text x="64" y="336" class="label">Узел B опережает узел A</text>
  <text x="64" y="356" class="label">на +350 мс из-за дрейфа</text>

  <line x1="332" y1="314" x2="366" y2="314" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="372" y="216" width="296" height="196" rx="6" class="box-accent"/>
  <text x="520" y="246" text-anchor="middle" class="mono-blue">2. Узел A: HLC.Update(remote)</text>
  <text x="394" y="280" class="mono-sm">pt_A откатился до 900 мс</text>
  <text x="394" y="304" class="mono-bold">maxWall = max(900, 1000, 1250)</text>
  <text x="394" y="328" class="mono-orange">maxWall == remote.WallMS (1250)</text>
  <text x="394" y="356" class="mono-blue">last = (1250, 0+1, "A")</text>
  <text x="394" y="382" class="label">Причинность remote &lt; merged!</text>

  <line x1="668" y1="314" x2="702" y2="314" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="708" y="216" width="290" height="196" rx="6" class="box-warm"/>
  <text x="853" y="246" text-anchor="middle" class="mono-orange">3. Следующее локальное</text>
  <text x="730" y="280" class="mono-sm">pt_A всё ещё 905 мс</text>
  <text x="730" y="304" class="mono-sm">pt_A &lt;= last.WallMS</text>
  <text x="730" y="332" class="mono-bold">last = (1250, 2, "A")</text>
  <text x="730" y="366" class="label">Строгая монотонность</text>
  <text x="730" y="386" class="label">сохранена без блокировок</text>
'''
    },
    {
        "dir": M1, "filename": "cap-pacelc-decision-matrix.svg",
        "title": "МАТРИЦА PACELC: ПОВЕДЕНИЕ СИСТЕМ ПРИ РАЗРЫВЕ И В ШТАТНОМ РЕЖИМЕ",
        "subtitle": "Почему CAP (только Partition) не объясняет разницу задержек между Dynamo, Cassandra и RaftKV/Spanner",
        "caption": "Дерево решений PACELC: выбор между Availability и Consistency при разрыве сети (P) и между Latency и Consistency без разрыва (E)",
        "alt": "Дерево решений модели PACELC и классификация распределённых хранилищ",
        "body": '''
  <rect x="42" y="102" width="220" height="90" rx="6" class="box-dark"/>
  <text x="152" y="140" text-anchor="middle" class="mono-bold">Есть разрыв сети?</text>
  <text x="152" y="164" text-anchor="middle" class="label">(Network Partition P)</text>

  <line x1="262" y1="130" x2="335" y2="130" class="line-orange" marker-end="url(#arrowOrange)"/>
  <text x="298" y="122" text-anchor="middle" class="mono-orange">ДА (P)</text>

  <line x1="152" y1="192" x2="152" y2="290" class="line-blue"/>
  <line x1="152" y1="290" x2="335" y2="290" class="line-blue" marker-end="url(#arrowBlue)"/>
  <text x="245" y="280" text-anchor="middle" class="mono-blue">НЕТ — норма (Else E)</text>

  <rect x="340" y="96" width="315" height="68" rx="4" class="box-warm"/>
  <text x="497" y="124" text-anchor="middle" class="mono-orange">PA: Доступность (Availability)</text>
  <text x="497" y="146" text-anchor="middle" class="label">Обе половины пишут (Dynamo, Cassandra)</text>

  <rect x="340" y="176" width="315" height="68" rx="4" class="box-accent"/>
  <text x="497" y="204" text-anchor="middle" class="mono-blue">PC: Согласованность (Consistency)</text>
  <text x="497" y="226" text-anchor="middle" class="label">Меньшинство отказывает (RaftKV, etcd)</text>

  <rect x="340" y="262" width="315" height="68" rx="4" class="box-warm"/>
  <text x="497" y="290" text-anchor="middle" class="mono-orange">EL: Минимальная задержка (Latency)</text>
  <text x="497" y="312" text-anchor="middle" class="label">Асинхронная репликация (Dynamo PA/EL)</text>

  <rect x="340" y="344" width="315" height="68" rx="4" class="box-accent"/>
  <text x="497" y="372" text-anchor="middle" class="mono-blue">EC: Согласованность в норме</text>
  <text x="497" y="394" text-anchor="middle" class="label">Ждём кворум RTT (RaftKV PC/EC, Spanner)</text>

  <rect x="688" y="96" width="310" height="316" rx="6" class="box"/>
  <text x="843" y="128" text-anchor="middle" class="mono-bold">Профиль реальных систем</text>
  <rect x="708" y="148" width="270" height="58" class="box-warm"/>
  <text x="843" y="172" text-anchor="middle" class="mono-orange">PA/EL: Cassandra, Dynamo</text>
  <text x="843" y="192" text-anchor="middle" class="label">Быстро всегда, конфликты через CRDT/LWW</text>
  <rect x="708" y="220" width="270" height="58" class="box-dark"/>
  <text x="843" y="244" text-anchor="middle" class="mono-bold">PA/EC: MongoDB (настраив.)</text>
  <text x="843" y="264" text-anchor="middle" class="label">Опасность устаревших чтений без majority</text>
  <rect x="708" y="292" width="270" height="58" class="box-accent"/>
  <text x="843" y="316" text-anchor="middle" class="mono-blue">PC/EC: RaftKV, etcd, Spanner</text>
  <text x="843" y="336" text-anchor="middle" class="label">Линейность важнее локальной задержки</text>
  <text x="843" y="384" text-anchor="middle" class="label">Кворум R+W &gt; N гибко сдвигает границу</text>
'''
    },
    # --- МОДУЛЬ 2 ---
    {
        "dir": M2, "filename": "raft-election-and-prevote.svg",
        "title": "РАСЩЕПЛЕНИЕ СЕТИ В RAFT: БЕЗ PRE-VOTE И С PRE-VOTE",
        "subtitle": "Почему изолированный узел накручивает currentTerm до миллионов и роняет здорового лидера при возврате",
        "caption": "Механизм Pre-Vote в Raft: изолированный узел n3 сначала проверяет достижимость кворума, не увеличивая свой currentTerm",
        "alt": "Сравнение выборов Raft с протоколом Pre-Vote и без него при изоляции одного узла",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-warm"/>
  <text x="274" y="128" text-anchor="middle" class="mono-orange">БЕЗ PRE-VOTE (Шторм перевыборов)</text>
  <rect x="68" y="150" width="412" height="56" class="box"/>
  <text x="274" y="174" text-anchor="middle" class="mono-bold">1. n3 отрезан от n1, n2 (Term=5)</text>
  <text x="274" y="194" text-anchor="middle" class="label">Таймер истекает → n3 крутит Term = 6, 7 ... 420</text>
  <rect x="68" y="222" width="412" height="56" class="box"/>
  <text x="274" y="246" text-anchor="middle" class="mono-bold">2. Сеть чинится → n3 шлёт RequestVote(420)</text>
  <text x="274" y="266" text-anchor="middle" class="label">Лидер n1 видит Term 420 &gt; 5 и падает в Follower!</text>
  <rect x="68" y="294" width="412" height="102" class="box-dark"/>
  <text x="274" y="324" text-anchor="middle" class="mono-orange">3. Итог: кластер встаёт без лидера</text>
  <text x="274" y="346" text-anchor="middle" class="label">Лог n3 устарел — он не победит, но уже</text>
  <text x="274" y="366" text-anchor="middle" class="label">сбил работающего лидера n1 и вызвал простой</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="128" text-anchor="middle" class="mono-blue">С PRE-VOTE (project/step02/raft.go)</text>
  <rect x="558" y="150" width="414" height="56" class="box"/>
  <text x="765" y="174" text-anchor="middle" class="mono-bold">1. n3 вызывает BuildPreVote()</text>
  <text x="765" y="194" text-anchor="middle" class="label">Шлёт Term=6, PreVote=true, но currentTerm = 5</text>
  <rect x="558" y="222" width="414" height="56" class="box"/>
  <text x="765" y="246" text-anchor="middle" class="mono-bold">2. Кворум не отвечает (изоляция)</text>
  <text x="765" y="266" text-anchor="middle" class="label">currentTerm на n3 остаётся равным 5!</text>
  <rect x="558" y="294" width="414" height="102" class="box"/>
  <text x="765" y="324" text-anchor="middle" class="mono-blue">3. Сеть чинится → n1 продолжает работу</text>
  <text x="765" y="346" text-anchor="middle" class="label">Heartbeat от n1 (Term=5) сразу сбрасывает</text>
  <text x="765" y="366" text-anchor="middle" class="label">таймер n3 с нулевым простоем кластера</text>
'''
    },
    {
        "dir": M2, "filename": "raft-log-replication-figure8.svg",
        "title": "РЕПЛИКАЦИЯ RAFT, БЫСТРЫЙ ОТКАТ КОНФЛИКТОВ И ПРАВИЛО FIGURE 8",
        "subtitle": "Почему лидер никогда не коммитит записи прошлых термов простым подсчётом большинства",
        "caption": "Правило Figure 8 и ускоренный откат nextIndex в AppendEntries через ConflictTerm и ConflictIndex",
        "alt": "Схема журналов лидера и подписчика в Raft с откатом конфликтов и правилом коммита Figure 8",
        "body": '''
  <rect x="42" y="98" width="956" height="145" rx="6" class="box"/>
  <text x="64" y="126" class="mono-bold">Быстрый откат конфликтов (ConflictTerm / ConflictIndex)</text>
  <text x="64" y="156" class="mono-sm">Leader (Term 6):</text>
  <rect x="210" y="138" width="60" height="28" class="box-accent"/><text x="240" y="157" text-anchor="middle" class="mono-sm">1:T1</text>
  <rect x="276" y="138" width="60" height="28" class="box-accent"/><text x="306" y="157" text-anchor="middle" class="mono-sm">2:T1</text>
  <rect x="342" y="138" width="60" height="28" class="box-accent"/><text x="372" y="157" text-anchor="middle" class="mono-sm">3:T6</text>
  <rect x="408" y="138" width="60" height="28" class="box-accent"/><text x="438" y="157" text-anchor="middle" class="mono-sm">4:T6</text>

  <text x="64" y="200" class="mono-sm">Follower:</text>
  <rect x="210" y="182" width="60" height="28" class="box-accent"/><text x="240" y="201" text-anchor="middle" class="mono-sm">1:T1</text>
  <rect x="276" y="182" width="60" height="28" class="box-warm"/><text x="306" y="201" text-anchor="middle" class="mono-orange">2:T4</text>
  <rect x="342" y="182" width="60" height="28" class="box-warm"/><text x="372" y="201" text-anchor="middle" class="mono-orange">3:T4</text>
  <rect x="408" y="182" width="60" height="28" class="box-warm"/><text x="438" y="201" text-anchor="middle" class="mono-orange">4:T4</text>
  <text x="500" y="176" class="mono-blue">Ответ: ConflictTerm=4, ConflictIndex=2</text>
  <text x="500" y="200" class="label">Лидер перескакивает весь Term 4 за 1 RTT вместо -1 шаг за шагом</text>

  <rect x="42" y="262" width="956" height="156" rx="6" class="box-warm"/>
  <text x="64" y="292" class="mono-orange">Правило безопасности Figure 8 (Ongaro &amp; Ousterhout)</text>
  <text x="64" y="320" class="label">1. Старая запись (индекс 2, Term 2) скопирована на большинство узлов, но ещё НЕ закоммичена.</text>
  <text x="64" y="344" class="label">2. Если лидер Term 4 закоммитит её напрямую, а затем упадёт — новый лидер Term 3 с записью T3 может перезаписать индекс 2!</text>
  <text x="64" y="374" class="mono-bold">Инвариант в step02/raft.go: candidateCommit принимается ТОЛЬКО при termAt(candidateCommit) == currentTerm</text>
  <text x="64" y="398" class="label">Записи прошлых термов коммитятся косвенно — как только зафиксирована хоть одна запись текущего терма.</text>
'''
    },
    {
        "dir": M2, "filename": "raft-readindex-and-snapshots.svg",
        "title": "LINEARIZABLE READINDEX И КОМПАКТИЗАЦИЯ СНАПШОТОВ RAFT",
        "subtitle": "Чтение без записи в журнал + защита диска от бесконечного роста WAL (Blind Spot #5)",
        "caption": "Два механизма production-кластера Raft: подтверждение лидера через ReadIndex и усечение префикса журнала через CompactSnapshot",
        "alt": "Схема работы Linearizable ReadIndex и компактизации журнала через Snapshot и InstallSnapshot",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-accent"/>
  <text x="274" y="128" text-anchor="middle" class="mono-blue">ReadIndex (Линейное чтение без WAL)</text>
  <rect x="68" y="150" width="412" height="54" class="box"/>
  <text x="274" y="174" text-anchor="middle" class="mono-bold">1. Лидер фиксирует readIdx = commitIndex</text>
  <text x="274" y="194" text-anchor="middle" class="label">Не пишет NOP в диск — экономит IOPS</text>
  <rect x="68" y="220" width="412" height="68" class="box"/>
  <text x="274" y="246" text-anchor="middle" class="mono-bold">2. Рассылка Heartbeat (AppendEntries)</text>
  <text x="274" y="266" text-anchor="middle" class="label">Изолированный старый лидер не наберёт</text>
  <text x="274" y="280" text-anchor="middle" class="label">кворум и вернёт ErrStaleRead (никаких Stale Read)</text>
  <rect x="68" y="304" width="412" height="90" class="box-dark"/>
  <text x="274" y="332" text-anchor="middle" class="mono-blue">3. Ждём lastApplied &gt;= readIdx → LocalGet</text>
  <text x="274" y="356" text-anchor="middle" class="label">Безопасно даже при сильном дрейфе часов</text>
  <text x="274" y="376" text-anchor="middle" class="label">(в отличие от хрупкого Lease Read)</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box"/>
  <text x="765" y="128" text-anchor="middle" class="mono-bold">Log Compaction &amp; InstallSnapshot</text>
  <rect x="558" y="150" width="414" height="72" class="box-dark"/>
  <text x="765" y="176" text-anchor="middle" class="mono-bold">CompactSnapshot(uptoIndex=8)</text>
  <text x="765" y="198" text-anchor="middle" class="label">Снимок kv[1..8] + сброс префикса WAL [1..8]</text>
  <rect x="558" y="238" width="414" height="68" class="box-warm"/>
  <text x="765" y="264" text-anchor="middle" class="mono-orange">Новый узел: nextIndex (1) &lt;= snapshotIndex (8)</text>
  <text x="765" y="284" text-anchor="middle" class="label">Обычный AppendEntries невозможен — записей нет</text>
  <rect x="558" y="322" width="414" height="72" class="box-accent"/>
  <text x="765" y="348" text-anchor="middle" class="mono-blue">InstallSnapshot RPC → хвост [9..10]</text>
  <text x="765" y="370" text-anchor="middle" class="label">Передаём срез JSON/чанками и досылаем хвост</text>
'''
    },
    {
        "dir": M2, "filename": "distributed-locks-fencing-tokens.svg",
        "title": "РАСПРЕДЕЛЁННЫЕ БЛОКИРОВКИ: ЗОМБИ-ПАУЗА И FENCING TOKENS",
        "subtitle": "Почему TTL и даже Redis Lua-разблокировка не спасают от перезаписи без монотонного токена в хранилище",
        "caption": "Гонка при паузе процесса-держателя блокировки и отсечение просроченной записи хранилищем по Fencing Token",
        "alt": "Таймлайн срыва блокировки по TTL из-за паузы GC и защита через Fencing Tokens",
        "body": '''
  <rect x="42" y="102" width="956" height="314" rx="6" class="box"/>
  <rect x="65" y="130" width="160" height="44" class="box-warm"/><text x="145" y="157" text-anchor="middle" class="mono-orange">Worker 1</text>
  <rect x="65" y="230" width="160" height="44" class="box-accent"/><text x="145" y="257" text-anchor="middle" class="mono-blue">Lock Service</text>
  <rect x="65" y="330" width="160" height="44" class="box-dark"/><text x="145" y="357" text-anchor="middle" class="mono-bold">Storage / DB</text>

  <line x1="255" y1="152" x2="965" y2="152" class="line-dash"/>
  <line x1="255" y1="252" x2="965" y2="252" class="line-dash"/>
  <line x1="255" y1="352" x2="965" y2="352" class="line-dash"/>

  <rect x="270" y="130" width="120" height="42" class="box"/><text x="330" y="155" text-anchor="middle" class="mono-sm">Lock → tok=33</text>
  <rect x="415" y="126" width="220" height="50" class="box-warm"/>
  <text x="525" y="148" text-anchor="middle" class="mono-orange">STW GC / Freeze (15s)</text>
  <text x="525" y="166" text-anchor="middle" class="label">TTL 10s истёк!</text>

  <rect x="520" y="228" width="160" height="46" class="box-accent"/>
  <text x="600" y="248" text-anchor="middle" class="mono-blue">Worker 2: tok=34</text>
  <text x="600" y="266" text-anchor="middle" class="label">Пишет с token=34</text>
  <line x1="600" y1="274" x2="640" y2="328" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="615" y="328" width="145" height="48" class="box-accent"/>
  <text x="687" y="348" text-anchor="middle" class="mono-blue">last_tok = 34</text>
  <text x="687" y="366" text-anchor="middle" class="label">Принято OK</text>

  <line x1="690" y1="172" x2="810" y2="328" class="line-orange" marker-end="url(#arrowOrange)"/>
  <text x="795" y="220" class="mono-orange">Проснулся: Write(tok=33)</text>

  <rect x="785" y="328" width="190" height="48" class="box-warm"/>
  <text x="880" y="348" text-anchor="middle" class="mono-orange">33 &lt; 34 → REJECT!</text>
  <text x="880" y="366" text-anchor="middle" class="label">Lua DEL не тронет tok=34</text>
'''
    },
    # --- МОДУЛЬ 3 ---
    {
        "dir": M3, "filename": "consistency-spectrum-ryw.svg",
        "title": "READ-YOUR-WRITES С ЧИСЛОВЫМ UINT64 LSN ПРОТИВ ЛЕКСИКОГРАФИИ",
        "subtitle": "Почему сравнение строковых LSN ломает маршрутизацию реплик («100» &lt; «20») и как устроен RYW-роутер",
        "caption": "Маршрутизация чтений по монотонному uint64 LSN (project/step03/quorum.go): отстающая реплика обходится через Primary",
        "alt": "Схема маршрутизатора Read-Your-Writes с сравнением uint64 LSN вместо строкового сравнения",
        "body": '''
  <rect x="42" y="102" width="265" height="312" rx="6" class="box-accent"/>
  <text x="174" y="132" text-anchor="middle" class="mono-blue">Клиент (Сессия)</text>
  <rect x="64" y="156" width="220" height="72" class="box"/>
  <text x="174" y="182" text-anchor="middle" class="mono-bold">1. Write → Primary</text>
  <text x="174" y="204" text-anchor="middle" class="label">Получил LSN = 100 (uint64)</text>
  <rect x="64" y="250" width="220" height="140" class="box-warm"/>
  <text x="174" y="278" text-anchor="middle" class="mono-orange">Опасная ошибка строк:</text>
  <text x="174" y="302" text-anchor="middle" class="mono-sm">"100" &lt; "20" == true!</text>
  <text x="174" y="330" text-anchor="middle" class="label">Строка "20" кажется</text>
  <text x="174" y="348" text-anchor="middle" class="label">«новее» 100, и клиент</text>
  <text x="174" y="366" text-anchor="middle" class="label">читает старые данные</text>

  <line x1="307" y1="200" x2="365" y2="200" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="370" y="102" width="285" height="312" rx="6" class="box"/>
  <text x="512" y="132" text-anchor="middle" class="mono-bold">RYW Router (step03)</text>
  <rect x="392" y="160" width="240" height="84" class="box-dark"/>
  <text x="512" y="188" text-anchor="middle" class="mono-bold">replica.LSN() &gt;= minLSN?</text>
  <text x="512" y="212" text-anchor="middle" class="mono-sm">20 &gt;= 100 → false</text>
  <rect x="392" y="266" width="240" height="122" class="box-accent"/>
  <text x="512" y="294" text-anchor="middle" class="mono-blue">ParsePGWAL(X/Y → uint64)</text>
  <text x="512" y="318" text-anchor="middle" class="label">Сдвигаем верхние 32 бита</text>
  <text x="512" y="338" text-anchor="middle" class="label">сегмента и склеиваем со</text>
  <text x="512" y="358" text-anchor="middle" class="label">смещением в uint64</text>

  <line x1="655" y1="185" x2="725" y2="165" class="line-orange" marker-end="url(#arrowOrange)"/>
  <line x1="655" y1="255" x2="725" y2="310" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="730" y="102" width="268" height="145" rx="6" class="box-warm"/>
  <text x="864" y="134" text-anchor="middle" class="mono-orange">Replica (LSN = 20)</text>
  <text x="864" y="162" text-anchor="middle" class="label">Отстала на 80 записей</text>
  <text x="864" y="186" text-anchor="middle" class="mono-sm">Пропускается для сессии</text>
  <text x="864" y="214" text-anchor="middle" class="label">Остальные клиенты читают ОК</text>

  <rect x="730" y="268" width="268" height="146" rx="6" class="box-accent"/>
  <text x="864" y="300" text-anchor="middle" class="mono-blue">Primary (LSN = 100)</text>
  <text x="864" y="328" text-anchor="middle" class="label">Fallback при 20 &lt; 100</text>
  <text x="864" y="354" text-anchor="middle" class="mono-bold">Возвращает свежие данные</text>
  <text x="864" y="380" text-anchor="middle" class="label">Read-Your-Writes соблюдено</text>
'''
    },
    {
        "dir": M3, "filename": "quorum-nwr-and-read-repair.svg",
        "title": "КВОРУМНАЯ ЗАПИСЬ И ДВУХПРОХОДНЫЙ READ REPAIR",
        "subtitle": "Почему нельзя отменять запись на оставшиеся N-W узлы и почему инкрементальный ремонт пропускает равные метки",
        "caption": "Корректный цикл Quorum Write (context.WithoutCancel для N-W) и двухпроходный ReadWithRepair в project/step03/quorum.go",
        "alt": "Схема кворумной записи без отмены фоновых реплик и двухпроходного Read Repair",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-accent"/>
  <text x="274" y="128" text-anchor="middle" class="mono-blue">Quorum Write (N=3, W=2)</text>
  <rect x="68" y="150" width="412" height="58" class="box"/>
  <text x="274" y="176" text-anchor="middle" class="mono-bold">QuorumSize(len(replicas) + 1)</text>
  <text x="274" y="196" text-anchor="middle" class="label">Для N=2: 2/2+1 = 2 (ошибка len(replicas)/2+1 даёт 1!)</text>
  <rect x="68" y="224" width="412" height="72" class="box"/>
  <text x="274" y="250" text-anchor="middle" class="mono-bold">bgCtx := context.WithoutCancel(ctx)</text>
  <text x="274" y="270" text-anchor="middle" class="label">Клиенту отвечаем после W=2 подтверждений,</text>
  <text x="274" y="286" text-anchor="middle" class="label">но N-W реплика НЕ отменяется и доезжает в фоне</text>
  <rect x="68" y="312" width="412" height="84" class="box-dark"/>
  <text x="274" y="340" text-anchor="middle" class="mono-bold">Буфер results := make(chan error, N)</text>
  <text x="274" y="362" text-anchor="middle" class="label">Ни одна горутина фоновой записи не утекает</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-warm"/>
  <text x="765" y="128" text-anchor="middle" class="mono-orange">Двухпроходный ReadWithRepair</text>
  <rect x="558" y="150" width="414" height="68" class="box"/>
  <text x="765" y="176" text-anchor="middle" class="mono-bold">Входы: r1(v=10), r2(v=10), r3(v=20)</text>
  <text x="765" y="198" text-anchor="middle" class="label">Наивный 1-проходный цикл на r2(10 == 10) забывал r2!</text>
  <rect x="558" y="234" width="414" height="68" class="box-accent"/>
  <text x="765" y="260" text-anchor="middle" class="mono-blue">Проход 1: Сбор ответов и поиск maxVersion = 20</text>
  <text x="765" y="282" text-anchor="middle" class="label">Сравниваем Version (uint64) + tie-breaker UpdatedBy</text>
  <rect x="558" y="318" width="414" height="78" class="box"/>
  <text x="765" y="344" text-anchor="middle" class="mono-orange">Проход 2: Ремонт ВСЕХ с val.Version &lt; 20</text>
  <text x="765" y="366" text-anchor="middle" class="label">И r1, и r2 гарантированно получают версию 20</text>
'''
    },
    {
        "dir": M3, "filename": "vector-clock-causality-dag.svg",
        "title": "VECTOR CLOCKS: ОТСЛЕЖИВАНИЕ ПРИЧИННОСТИ И ЗАЩИТА ОТ COPYLOCKS",
        "subtitle": "Отличие OrderBefore от OrderConcurrent (конфликта) и безопасная передача *VectorClock без копирования мьютекса",
        "caption": "Диаграмма векторных часов на двух узлах и передача снимка Snapshot() по указателю без нарушения go vet copylocks",
        "alt": "Схема векторных часов с выявлением конкурентных обновлений и защитой от copylocks",
        "body": '''
  <rect x="42" y="102" width="530" height="314" rx="6" class="box"/>
  <text x="307" y="132" text-anchor="middle" class="mono-bold">События и сравнение векторов</text>
  <rect x="66" y="156" width="155" height="58" class="box-accent"/><text x="143" y="182" text-anchor="middle" class="mono-blue">n1: [n1:1]</text><text x="143" y="202" text-anchor="middle" class="label">Increment()</text>
  <line x1="221" y1="185" x2="275" y2="185" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="280" y="156" width="265" height="58" class="box-dark"/><text x="412" y="182" text-anchor="middle" class="mono-bold">n2 после Merge: [n1:1, n2:1]</text><text x="412" y="202" text-anchor="middle" class="label">n1 OrderBefore n2</text>

  <rect x="66" y="246" width="215" height="62" class="box-warm"/><text x="173" y="272" text-anchor="middle" class="mono-orange">Ветка A: [n1:2, n2:1]</text><text x="173" y="294" text-anchor="middle" class="label">Параллельная запись 1</text>
  <rect x="315" y="246" width="230" height="62" class="box-warm"/><text x="430" y="272" text-anchor="middle" class="mono-orange">Ветка B: [n1:1, n2:2]</text><text x="430" y="294" text-anchor="middle" class="label">Параллельная запись 2</text>
  <text x="307" y="346" text-anchor="middle" class="mono-orange">A &lt;&gt; B → OrderConcurrent (оба Siblings в ответ!)</text>
  <text x="307" y="376" text-anchor="middle" class="label">Часы Лэмпорта этот конфликт не отличили бы от порядка</text>

  <rect x="598" y="102" width="400" height="314" rx="6" class="box-accent"/>
  <text x="798" y="132" text-anchor="middle" class="mono-blue">Защита от go vet copylocks</text>
  <rect x="622" y="156" width="352" height="106" class="box-warm"/>
  <text x="798" y="182" text-anchor="middle" class="mono-orange">ЗАПРЕЩЕНО по значению:</text>
  <text x="798" y="206" text-anchor="middle" class="mono-sm">type Cart struct { VClock VectorClock }</text>
  <text x="798" y="228" text-anchor="middle" class="mono-sm">for _, s := range siblings // копирует mu!</text>
  <text x="798" y="248" text-anchor="middle" class="label">Ломает инвариант sync.RWMutex</text>

  <rect x="622" y="280" width="352" height="114" class="box"/>
  <text x="798" y="306" text-anchor="middle" class="mono-blue">ПРАВИЛЬНО (project/step03):</text>
  <text x="798" y="330" text-anchor="middle" class="mono-sm">VClock *VectorClock</text>
  <text x="798" y="352" text-anchor="middle" class="mono-sm">snap := other.Snapshot() // maps.Clone</text>
  <text x="798" y="374" text-anchor="middle" class="label">Только чистая карта uint64, 0 копий mutex</text>
'''
    },
    {
        "dir": M3, "filename": "crdt-gcounter-lattice-merge.svg",
        "title": "CRDT G-COUNTER: ПОЛУРЕШЁТКА И СЛИЯНИЕ БЕЗ AB-BA DEADLOCK",
        "subtitle": "Почему встречный захват двух мьютексов в Merge вешает кластер и как Snapshot разрывает цикл блокировок",
        "caption": "Аксиомы полурешётки (ACI) для G-Counter и устранение AB-BA deadlock в методе Merge через StateCopy()",
        "alt": "Схема полурешётки G-Counter CRDT и устранения взаимной блокировки AB-BA в Go",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-warm"/>
  <text x="274" y="128" text-anchor="middle" class="mono-orange">AB-BA DEADLOCK (Кандидат 3)</text>
  <rect x="68" y="152" width="412" height="82" class="box"/>
  <text x="274" y="178" text-anchor="middle" class="mono-bold">G1: A.Merge(B)</text>
  <text x="274" y="200" text-anchor="middle" class="mono-sm">1) A.mu.Lock()  → ждёт B.mu.RLock()</text>
  <text x="274" y="220" text-anchor="middle" class="label">Держит A, просит B</text>
  <rect x="68" y="250" width="412" height="82" class="box"/>
  <text x="274" y="276" text-anchor="middle" class="mono-bold">G2: B.Merge(A)</text>
  <text x="274" y="298" text-anchor="middle" class="mono-sm">1) B.mu.Lock()  → ждёт A.mu.RLock()</text>
  <text x="274" y="318" text-anchor="middle" class="label">Держит B, просит A → вечный завис</text>
  <text x="274" y="370" text-anchor="middle" class="mono-orange">Два мьютекса одновременно = риск дедлока</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="128" text-anchor="middle" class="mono-blue">БЕЗ ДЕДЛОКА (project/step03/quorum.go)</text>
  <rect x="558" y="152" width="414" height="72" class="box"/>
  <text x="765" y="178" text-anchor="middle" class="mono-blue">Шаг 1: remote := other.StateCopy()</text>
  <text x="765" y="200" text-anchor="middle" class="label">Берём RLock только на other, клонируем map, отпускаем</text>
  <rect x="558" y="240" width="414" height="72" class="box"/>
  <text x="765" y="266" text-anchor="middle" class="mono-bold">Шаг 2: g.mu.Lock(); max(g[n], remote[n])</text>
  <text x="765" y="288" text-anchor="middle" class="label">В один момент захвачен ровно ОДИН мьютекс</text>
  <rect x="558" y="328" width="414" height="68" class="box-dark"/>
  <text x="765" y="354" text-anchor="middle" class="mono-bold">Свойства ACI: A∪B=B∪A, (A∪B)∪C=A∪(B∪C), A∪A=A</text>
  <text x="765" y="376" text-anchor="middle" class="label">Состояние гарантированно сходится без координатора</text>
'''
    },
    # --- МОДУЛЬ 4 ---
    {
        "dir": M4, "filename": "dns-keepalive-pinning.svg",
        "title": "ПОЧЕМУ В GO ТРАФИК ЗАЛИПАЕТ НА ОДНОМ ПОДЕ БЕЗ КЭША DNS",
        "subtitle": "Развенчание мифа о кэше в net.Resolver и реальная причина перекоса — пул Keep-Alive в http.Transport",
        "caption": "Механизм залипания соединений в http.Transport: постоянный TCP-сокет обходит DNS-балансировку при масштабировании подов",
        "alt": "Схема залипания HTTP Keep-Alive соединений в Go при добавлении новых подов в Kubernetes",
        "body": '''
  <rect x="42" y="102" width="290" height="312" rx="6" class="box"/>
  <text x="187" y="132" text-anchor="middle" class="mono-bold">Клиент на Go (http.Client)</text>
  <rect x="64" y="156" width="246" height="90" class="box-accent"/>
  <text x="187" y="182" text-anchor="middle" class="mono-blue">net.Resolver (NO cache!)</text>
  <text x="187" y="204" text-anchor="middle" class="label">На каждый DialContext честно</text>
  <text x="187" y="224" text-anchor="middle" class="label">опрашивает DNS (/etc/resolv.conf)</text>
  <rect x="64" y="268" width="246" height="122" class="box-warm"/>
  <text x="187" y="294" text-anchor="middle" class="mono-orange">http.Transport Idle Pool</text>
  <text x="187" y="318" text-anchor="middle" class="label">Держит открытый TCP-сокет</text>
  <text x="187" y="338" text-anchor="middle" class="label">→ новый Dial не вызывается</text>
  <text x="187" y="358" text-anchor="middle" class="label">→ DNS больше не опрашивается!</text>

  <line x1="332" y1="320" x2="625" y2="180" class="line-orange" marker-end="url(#arrowOrange)"/>
  <text x="485" y="224" text-anchor="middle" class="mono-orange">100% запросов по Keep-Alive</text>

  <rect x="630" y="102" width="368" height="118" rx="6" class="box-warm"/>
  <text x="814" y="134" text-anchor="middle" class="mono-orange">Pod 1 (10.0.1.10) — Перегружен!</text>
  <text x="814" y="162" text-anchor="middle" class="label">Успел получить старый коннект до скейла</text>
  <text x="814" y="184" text-anchor="middle" class="label">CPU 98%, очередь горутин растёт</text>

  <rect x="630" y="242" width="368" height="80" rx="6" class="box-dark"/>
  <text x="814" y="274" text-anchor="middle" class="mono-bold">Pod 2 (10.0.1.11) — 0% трафика</text>
  <text x="814" y="298" text-anchor="middle" class="label">Добавлен HPA 5 минут назад, простаивает</text>

  <rect x="630" y="338" width="368" height="76" rx="6" class="box-accent"/>
  <text x="814" y="366" text-anchor="middle" class="mono-blue">Лечение: MaxConnLifetime / L7 Proxy /</text>
  <text x="814" y="388" text-anchor="middle" class="label">Client-side gRPC round_robin resolver</text>
'''
    },
    {
        "dir": M4, "filename": "retry-storm-full-jitter.svg",
        "title": "RETRY STORM ПРОТИВ FULL JITTER И ОТСЕЧЕНИЯ PERMANENTERROR",
        "subtitle": "Почему одинаковый экспоненциальный бэкофф синхронизирует удары по базе, а return true удваивает сбои",
        "caption": "Сравнение синхронных всплесков ретраев (без джиттера) с равномерным распределением Full Jitter и фильтром IsTransient",
        "alt": "График сравнения синхронных повторов Retry Storm и случайного разброса Full Jitter",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-warm"/>
  <text x="274" y="128" text-anchor="middle" class="mono-orange">Без Jitter: Синхронная волна (Thundering Herd)</text>
  <line x1="75" y1="315" x2="475" y2="315" class="line"/>
  <rect x="95" y="170" width="36" height="145" class="box-warm"/>
  <rect x="195" y="170" width="36" height="145" class="box-warm"/>
  <rect x="335" y="170" width="36" height="145" class="box-warm"/>
  <text x="113" y="336" text-anchor="middle" class="mono-sm">t=0s</text>
  <text x="213" y="336" text-anchor="middle" class="mono-sm">t=2s</text>
  <text x="353" y="336" text-anchor="middle" class="mono-sm">t=4s</text>
  <text x="274" y="370" text-anchor="middle" class="label">Все 1000 клиентов бьют в базу строго</text>
  <text x="274" y="390" text-anchor="middle" class="label">в одну и ту же миллисекунду</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="128" text-anchor="middle" class="mono-blue">Full Jitter + Чистый IsTransient (step04)</text>
  <line x1="565" y1="315" x2="965" y2="315" class="line"/>
  <rect x="580" y="265" width="22" height="50" class="box-accent"/>
  <rect x="615" y="275" width="22" height="40" class="box-accent"/>
  <rect x="650" y="260" width="22" height="55" class="box-accent"/>
  <rect x="685" y="270" width="22" height="45" class="box-accent"/>
  <rect x="720" y="268" width="22" height="47" class="box-accent"/>
  <rect x="755" y="278" width="22" height="37" class="box-accent"/>
  <rect x="790" y="262" width="22" height="53" class="box-accent"/>
  <rect x="825" y="272" width="22" height="43" class="box-accent"/>
  <rect x="860" y="266" width="22" height="49" class="box-accent"/>
  <rect x="895" y="274" width="22" height="41" class="box-accent"/>
  <text x="765" y="344" text-anchor="middle" class="mono-sm">sleep = rand(0, min(cap, base * 2^attempt))</text>
  <text x="765" y="372" text-anchor="middle" class="label">400/401/404 → PermanentError (0 повторов!)</text>
  <text x="765" y="392" text-anchor="middle" class="label">Без устаревшего netErr.Temporary()</text>
'''
    },
    {
        "dir": M4, "filename": "circuit-breaker-fsm-halfopen.svg",
        "title": "АВТОМАТ CIRCUIT BREAKER И КВОТА HALF-OPEN",
        "subtitle": "Переходы Closed ↔ Open ↔ Half-Open и обработка ErrOpenState / ErrTooManyRequests в project/step04",
        "caption": "Конечный автомат Circuit Breaker: быстрый отказ в Open и защита от лавины пробных запросов в Half-Open",
        "alt": "Диаграмма состояний Circuit Breaker: Closed, Open и Half-Open с квотой MaxRequests",
        "body": '''
  <rect x="65" y="135" width="240" height="145" rx="8" class="box-accent"/>
  <text x="185" y="172" text-anchor="middle" class="mono-blue">CLOSED</text>
  <text x="185" y="200" text-anchor="middle" class="label">Пропускает все запросы</text>
  <text x="185" y="222" text-anchor="middle" class="label">Считает failures подряд</text>
  <text x="185" y="246" text-anchor="middle" class="mono-sm">failures &gt;= maxFailures</text>

  <line x1="305" y1="205" x2="395" y2="205" class="line-orange" marker-end="url(#arrowOrange)"/>
  <text x="350" y="192" text-anchor="middle" class="mono-orange">Сбой</text>

  <rect x="400" y="135" width="245" height="145" rx="8" class="box-warm"/>
  <text x="522" y="172" text-anchor="middle" class="mono-orange">OPEN (Разомкнут)</text>
  <text x="522" y="200" text-anchor="middle" class="label">Мгновенно отбивает вызовы</text>
  <text x="522" y="222" text-anchor="middle" class="mono-sm">return ErrOpenState</text>
  <text x="522" y="246" text-anchor="middle" class="label">0 нагрузки на больную БД</text>

  <line x1="645" y1="205" x2="735" y2="205" class="line-blue" marker-end="url(#arrowBlue)"/>
  <text x="690" y="192" text-anchor="middle" class="mono-blue">openTimeout</text>

  <rect x="740" y="135" width="250" height="145" rx="8" class="box"/>
  <text x="865" y="172" text-anchor="middle" class="mono-bold">HALF-OPEN</text>
  <text x="865" y="200" text-anchor="middle" class="label">Пускает только halfOpenMax</text>
  <text x="865" y="222" text-anchor="middle" class="mono-orange">Лишним: ErrTooManyRequests</text>
  <text x="865" y="246" text-anchor="middle" class="label">Отказ пробы → снова Open</text>

  <path d="M 865 280 L 865 348 L 185 348 L 185 284" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="350" y="324" width="350" height="44" rx="4" class="box-accent"/>
  <text x="525" y="351" text-anchor="middle" class="mono-blue">Пробный запрос успешен → сброс в CLOSED</text>
  <text x="525" y="405" text-anchor="middle" class="label">Обязательно задавайте Timeout на http.Client (не http.DefaultClient), иначе горутина повиснет внутри CB</text>
'''
    },
    {
        "dir": M4, "filename": "singleflight-and-bulkhead.svg",
        "title": "SINGLEFLIGHT ПРОТИВ THUNDERING HERD И ИЗОЛЯЦИЯ BULKHEAD",
        "subtitle": "Схлопывание 1000 одновременных промахов кэша в один поход в БД (Blind Spot #2)",
        "caption": "Работа Singleflight[T] и изоляция отсеков Bulkhead: горячий ключ не пробивает базу, а сбой соседа не занимает все горутины",
        "alt": "Схема работы Singleflight для защиты кэша и семафора Bulkhead",
        "body": '''
  <rect x="42" y="98" width="540" height="320" rx="6" class="box-accent"/>
  <text x="312" y="128" text-anchor="middle" class="mono-blue">Singleflight[T].Do("hot-key", fn)</text>
  <rect x="65" y="156" width="145" height="46" class="box"/><text x="137" y="184" text-anchor="middle" class="mono-sm">Req #1 (лидер)</text>
  <rect x="65" y="216" width="145" height="46" class="box-dark"/><text x="137" y="244" text-anchor="middle" class="mono-sm">Req #2..#500</text>
  <rect x="65" y="276" width="145" height="46" class="box-dark"/><text x="137" y="304" text-anchor="middle" class="mono-sm">Ждут &lt;-c.done</text>

  <line x1="210" y1="179" x2="275" y2="179" class="line-blue" marker-end="url(#arrowBlue)"/>
  <line x1="210" y1="239" x2="275" y2="205" class="line-dash" marker-end="url(#arrow)"/>

  <rect x="280" y="156" width="275" height="108" class="box"/>
  <text x="417" y="184" text-anchor="middle" class="mono-bold">1 реальный запрос к БД</text>
  <text x="417" y="208" text-anchor="middle" class="label">Остальные 499 получают shared=true</text>
  <text x="417" y="232" text-anchor="middle" class="mono-sm">и тот же (val, err)</text>
  <text x="312" y="362" text-anchor="middle" class="label">Внутрипроцессная защита: используйте DoChan + context.WithoutCancel,</text>
  <text x="312" y="384" text-anchor="middle" class="label">чтобы отмена первого клиента не оборвала чтение всем остальным</text>

  <rect x="608" y="98" width="390" height="320" rx="6" class="box"/>
  <text x="803" y="128" text-anchor="middle" class="mono-bold">Изоляция отсеков (Bulkhead)</text>
  <rect x="632" y="156" width="342" height="106" class="box-warm"/>
  <text x="803" y="184" text-anchor="middle" class="mono-orange">Отсек A: Медленный отчёт (cap=10)</text>
  <text x="803" y="208" text-anchor="middle" class="label">Все 10 слотов заняты → 11-й сразу</text>
  <text x="803" y="230" text-anchor="middle" class="mono-sm">получает ErrBulkheadFull (429/503)</text>

  <rect x="632" y="282" width="342" height="106" class="box-accent"/>
  <text x="803" y="310" text-anchor="middle" class="mono-blue">Отсек B: Критический /kv/put (cap=64)</text>
  <text x="803" y="334" text-anchor="middle" class="label">Работает со штатным p99 = 3 мс,</text>
  <text x="803" y="356" text-anchor="middle" class="label">полностью защищён от перегрузки отсека A</text>
'''
    },
    # --- МОДУЛЬ 5 ---
    {
        "dir": M5, "filename": "aead-x25519-gcm-envelope.svg",
        "title": "ОБМЕН КЛЮЧАМИ X25519 (CRYPTO/ECDH) И ПАКЕТ AEAD AES-256-GCM",
        "subtitle": "Современный стек криптографии Go 1.24: без math/big аллокаций и с обязательной аутентификацией AAD",
        "caption": "Схема выработки общего ключа через crypto/ecdh X25519 и формат защищённого пакета AES-256-GCM (project/step05/security.go)",
        "alt": "Схема обмена ключами X25519 и шифрования с аутентификацией AES-256-GCM",
        "body": '''
  <rect x="42" y="102" width="450" height="145" rx="6" class="box-accent"/>
  <text x="267" y="132" text-anchor="middle" class="mono-blue">1. Выработка ключа (crypto/ecdh X25519)</text>
  <text x="68" y="164" class="mono-sm">Node A: privA.ECDH(pubB) ──┐</text>
  <text x="68" y="190" class="mono-sm">Node B: privB.ECDH(pubA) ──┴─→ SHA-256 → Key[32]</text>
  <text x="68" y="222" class="label">Константное время без утечки тайминга (bigmod/nistec)</text>

  <rect x="518" y="102" width="480" height="145" rx="6" class="box"/>
  <text x="758" y="132" text-anchor="middle" class="mono-bold">2. Генерация секретов (crypto/rand)</text>
  <text x="544" y="164" class="mono-sm">rand.Text() → криптостойкий ID сессии (Go 1.24)</text>
  <text x="544" y="190" class="mono-sm">rand.Int(rand.Reader, max) → без modulo bias</text>
  <text x="544" y="222" class="label">Никаких самодельных % max и rsa1024min (&lt;1024 запрещён)</text>

  <rect x="42" y="272" width="956" height="144" rx="6" class="box-dark"/>
  <text x="520" y="302" text-anchor="middle" class="mono-bold">3. Формат AEAD-шифротекста (EncryptAEAD / DecryptAEAD)</text>
  <rect x="75" y="324" width="180" height="58" class="box-warm"/><text x="165" y="349" text-anchor="middle" class="mono-orange">Nonce (12 B)</text><text x="165" y="369" text-anchor="middle" class="label">Никогда не повторять!</text>
  <rect x="265" y="324" width="315" height="58" class="box"/><text x="422" y="349" text-anchor="middle" class="mono-bold">Ciphertext (AES-256-CTR)</text><text x="422" y="369" text-anchor="middle" class="label">Конфиденциальность данных</text>
  <rect x="590" y="324" width="190" height="58" class="box-accent"/><text x="685" y="349" text-anchor="middle" class="mono-blue">GCM Tag (16 B)</text><text x="685" y="369" text-anchor="middle" class="label">Контроль целостности</text>
  <rect x="795" y="324" width="175" height="58" class="box"/><text x="882" y="349" text-anchor="middle" class="mono-sm">AAD: "term:7"</text><text x="882" y="369" text-anchor="middle" class="label">Не шифруется, но</text>
'''
    },
    {
        "dir": M5, "filename": "tls13-handshake-and-rapid-reset.svg",
        "title": "TLS 1.3 (1-RTT) И АТАКА HTTP/2 RAPID RESET (CVE-2023-44487)",
        "subtitle": "Как TLS 1.3 ускоряет установку соединения и почему поток RST_STREAM перегружал HTTP/2-серверы",
        "caption": "Рукопожатие TLS 1.3 за 1 RTT и механика DoS-атаки HTTP/2 Rapid Reset с лимитом MaxConcurrentStreams",
        "alt": "Схема 1-RTT рукопожатия TLS 1.3 и защиты от атаки HTTP/2 Rapid Reset",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-accent"/>
  <text x="274" y="128" text-anchor="middle" class="mono-blue">TLS 1.3 Handshake (всего 1 RTT)</text>
  <rect x="68" y="152" width="412" height="72" class="box"/>
  <text x="274" y="178" text-anchor="middle" class="mono-bold">ClientHello + KeyShare (X25519)</text>
  <text x="274" y="198" text-anchor="middle" class="label">Клиент сразу шлёт половину эфемерного ключа</text>
  <rect x="68" y="238" width="412" height="82" class="box"/>
  <text x="274" y="264" text-anchor="middle" class="mono-bold">ServerHello + {Cert, CertVerify, Finished}</text>
  <text x="274" y="286" text-anchor="middle" class="label">Сервер сразу шифрует сертификат и</text>
  <text x="274" y="304" text-anchor="middle" class="label">обеспечивает Perfect Forward Secrecy (ECDHE)</text>
  <rect x="68" y="334" width="412" height="62" class="box-dark"/>
  <text x="274" y="360" text-anchor="middle" class="mono-blue">0-RTT только для идемпотентных GET</text>
  <text x="274" y="378" text-anchor="middle" class="label">Иначе уязвимо к replay-атаке (425 Too Early)</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-warm"/>
  <text x="765" y="128" text-anchor="middle" class="mono-orange">HTTP/2 Rapid Reset (CVE-2023-44487)</text>
  <rect x="558" y="152" width="414" height="80" class="box"/>
  <text x="765" y="178" text-anchor="middle" class="mono-bold">Атака: HEADERS (Stream N) → RST_STREAM</text>
  <text x="765" y="200" text-anchor="middle" class="label">Счётчик активных стримов падает обратно до 0,</text>
  <text x="765" y="218" text-anchor="middle" class="label">но горутина сервера уже пошла в работу (CPU 100%)</text>
  <rect x="558" y="248" width="414" height="148" class="box"/>
  <text x="765" y="276" text-anchor="middle" class="mono-blue">Защита в net/http (golang.org/x/net/http2)</text>
  <text x="765" y="304" text-anchor="middle" class="label">• Счётчик частоты отменённых стримов</text>
  <text x="765" y="324" text-anchor="middle" class="label">• Ограничение MaxConcurrentStreams</text>
  <text x="765" y="344" text-anchor="middle" class="label">• Своевременное обновление Go toolchain</text>
  <text x="765" y="370" text-anchor="middle" class="mono-sm">OpenSSL SSL_write — user-space вызов, не сисколл</text>
'''
    },
    {
        "dir": M5, "filename": "mtls-spiffe-san-verification.svg",
        "title": "ВЗАИМНЫЙ TLS (MTLS) И ПРОВЕРКА SPIFFE URI В SAN",
        "subtitle": "Почему Subject.CommonName устарел (RFC 6125) и как VerifyPeerCertificate авторизует сервисы",
        "caption": "Двусторонняя проверка сертификатов mTLS в TLS 1.3 и валидация SPIFFE URI из расширения Subject Alternative Name",
        "alt": "Схема проверки mTLS сертификатов через SPIFFE URI SAN в VerifyPeerCertificate",
        "body": '''
  <rect x="42" y="102" width="290" height="312" rx="6" class="box"/>
  <text x="187" y="132" text-anchor="middle" class="mono-bold">Клиент (Gateway Pod)</text>
  <rect x="64" y="156" width="246" height="96" class="box-accent"/>
  <text x="187" y="182" text-anchor="middle" class="mono-blue">Листовой сертификат X.509</text>
  <text x="187" y="204" text-anchor="middle" class="mono-sm">SAN URI: spiffe://raftkv.local</text>
  <text x="187" y="222" text-anchor="middle" class="mono-sm">/ns/prod/sa/gateway</text>
  <text x="187" y="242" text-anchor="middle" class="label">ExtKeyUsage: ClientAuth</text>
  <rect x="64" y="272" width="246" height="120" class="box-warm"/>
  <text x="187" y="298" text-anchor="middle" class="mono-orange">Rogue Pod (dev)</text>
  <text x="187" y="320" text-anchor="middle" class="mono-sm">.../ns/dev/sa/rogue</text>
  <text x="187" y="342" text-anchor="middle" class="label">Подписан тем же CA, но</text>
  <text x="187" y="362" text-anchor="middle" class="label">отклонён на TLS-рукопожатии</text>

  <line x1="332" y1="220" x2="395" y2="220" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="400" y="102" width="598" height="312" rx="6" class="box-accent"/>
  <text x="699" y="132" text-anchor="middle" class="mono-blue">Сервер RaftKV (step05.ServerTLSConfig)</text>
  <rect x="425" y="154" width="548" height="72" class="box"/>
  <text x="699" y="180" text-anchor="middle" class="mono-bold">1. ClientAuth: tls.RequireAndVerifyClientCert (ClientCAs)</text>
  <text x="699" y="202" text-anchor="middle" class="label">Криптографически проверяет подпись CA и срок действия до запуска VerifyPeerCertificate</text>

  <rect x="425" y="242" width="548" height="78" class="box"/>
  <text x="699" y="268" text-anchor="middle" class="mono-bold">2. ExtractSPIFFEID(verifiedChains[0][0]) → cert.URIs</text>
  <text x="699" y="290" text-anchor="middle" class="label">Читаем SAN URIs, а НЕ Subject.CommonName (отключён с Go 1.15 / RFC 6125)</text>

  <rect x="425" y="334" width="548" height="62" class="box-dark"/>
  <text x="699" y="360" text-anchor="middle" class="mono-blue">3. slices.Contains(allowedSPIFFE, id) → OK или ErrForbidden</text>
  <text x="699" y="380" text-anchor="middle" class="label">Переиспользуйте http.Transport Keep-Alive, чтобы не платить за 2 цепочки на каждый RPC</text>
'''
    },
    {
        "dir": M5, "filename": "oauth2-pkce-and-redis-rotation.svg",
        "title": "РОТАЦИЯ REFRESH-ТОКЕНОВ В РАСПРЕДЕЛЁННОЙ СРЕДЕ (REDIS LUA)",
        "subtitle": "Почему локальный singleflight ломается за балансировщиком K8s и как grace-окно защищает параллельные вкладки",
        "caption": "Атомарная ротация Refresh-токенов в Redis Lua с 3-секундным grace-периодом и отзывом всей семьи при повторном использовании",
        "alt": "Схема распределённой ротации Refresh-токенов в Redis Lua с grace-окном и отзывом семьи",
        "body": '''
  <rect x="42" y="98" width="290" height="320" rx="6" class="box"/>
  <text x="187" y="128" text-anchor="middle" class="mono-bold">Параллельные запросы</text>
  <rect x="64" y="152" width="246" height="62" class="box-accent"/><text x="187" y="178" text-anchor="middle" class="mono-blue">Pod 1 ← Вкладка A (RT_v1)</text><text x="187" y="198" text-anchor="middle" class="label">Приходит первой</text>
  <rect x="64" y="230" width="246" height="62" class="box-dark"/><text x="187" y="256" text-anchor="middle" class="mono-bold">Pod 2 ← Вкладка B (RT_v1)</text><text x="187" y="276" text-anchor="middle" class="label">Через 20 мс (в grace 3s)</text>
  <rect x="64" y="308" width="246" height="86" class="box-warm"/><text x="187" y="334" text-anchor="middle" class="mono-orange">Атакующий (RT_v1)</text><text x="187" y="356" text-anchor="middle" class="label">Через 5 минут (после grace)</text><text x="187" y="376" text-anchor="middle" class="label">Повтор использованного токена</text>

  <line x1="332" y1="183" x2="395" y2="183" class="line-blue" marker-end="url(#arrowBlue)"/>
  <line x1="332" y1="261" x2="395" y2="261" class="line" marker-end="url(#arrow)"/>
  <line x1="332" y1="351" x2="395" y2="351" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="400" y="98" width="598" height="320" rx="6" class="box-accent"/>
  <text x="699" y="128" text-anchor="middle" class="mono-blue">Атомарный Redis Lua (sha256(token) + family_id)</text>
  <rect x="425" y="148" width="548" height="68" class="box"/>
  <text x="699" y="174" text-anchor="middle" class="mono-bold">status == "active" → переводим в "rotated"</text>
  <text x="699" y="196" text-anchor="middle" class="label">Выдаём RT_v2, кладём кэш пары в rt_grace (TTL 3s) → возврат OK</text>

  <rect x="425" y="230" width="548" height="68" class="box-dark"/>
  <text x="699" y="256" text-anchor="middle" class="mono-bold">status == "rotated" И rt_grace жив → возврат GRACE</text>
  <text x="699" y="278" text-anchor="middle" class="label">Вкладка B получает ту же пару (AT_v2, RT_v2) без срыва сессии</text>

  <rect x="425" y="312" width="548" height="84" class="box-warm"/>
  <text x="699" y="338" text-anchor="middle" class="mono-orange">status == "rotated" И rt_grace истёк → REVOKED!</text>
  <text x="699" y="360" text-anchor="middle" class="label">DEL всех ключей из SET rt_family:{id} — компрометированная</text>
  <text x="699" y="380" text-anchor="middle" class="label">цепочка уничтожается мгновенно (для всех реплик подов сразу)</text>
'''
    },
    # --- МОДУЛЬ 6 ---
    {
        "dir": M6, "filename": "ssrf-dialer-normalization.svg",
        "title": "ЗАЩИТА ОТ SSRF: НОРМАЛИЗАЦИЯ IPV4 ДО ПРОВЕРКИ И DIALCONTEXT",
        "subtitle": "Фикс бесконечной рекурсии isBlockedIP и защита от DNS Rebinding на уровне сетевого сокета",
        "caption": "Безопасный outbound HTTP-клиент (project/step06/appsec.go): однократное приведение ip.To4() и фильтрация внутри DialContext",
        "alt": "Схема защиты от SSRF с нормализацией IPv4-mapped IPv6 и проверкой IP в DialContext",
        "body": '''
  <rect x="42" y="102" width="445" height="314" rx="6" class="box-warm"/>
  <text x="264" y="132" text-anchor="middle" class="mono-orange">Ловушка рекурсии (Кандидат 1 M17)</text>
  <rect x="65" y="156" width="398" height="122" class="box"/>
  <text x="82" y="182" class="mono-sm">// Для публичного 8.8.8.8 ip.To4() != nil ВСЕГДА!</text>
  <text x="82" y="206" class="mono-orange">if ip4 := ip.To4(); ip4 != nil &#123;</text>
  <text x="82" y="228" class="mono-orange">    return isBlockedIP(ip4) // stack overflow!</text>
  <text x="82" y="250" class="mono-orange">&#125;</text>
  <rect x="65" y="294" width="398" height="100" class="box-dark"/>
  <text x="264" y="322" text-anchor="middle" class="mono-bold">Итог: fatal error: stack overflow</text>
  <text x="264" y="346" text-anchor="middle" class="label">Вебхук на любой легитимный внешний сайт</text>
  <text x="264" y="366" text-anchor="middle" class="label">роняет весь процесс Go (локальный DoS)</text>

  <rect x="515" y="102" width="483" height="314" rx="6" class="box-accent"/>
  <text x="756" y="132" text-anchor="middle" class="mono-blue">Эталон: IsBlockedIP + DialContext (step06)</text>
  <rect x="538" y="154" width="437" height="72" class="box"/>
  <text x="756" y="180" text-anchor="middle" class="mono-blue">1. if ip4 := ip.To4(); ip4 != nil &#123; ip = ip4 &#125;</text>
  <text x="756" y="202" text-anchor="middle" class="label">Разворачиваем ::ffff:127.0.0.1 один раз в начале без рекурсии</text>

  <rect x="538" y="240" width="437" height="74" class="box"/>
  <text x="756" y="266" text-anchor="middle" class="mono-bold">2. IsLoopback | IsPrivate | IsLinkLocal | IsUnspecified</text>
  <text x="756" y="288" text-anchor="middle" class="label">Блокируем 127.0.0.0/8, 10.0.0.0/8, 169.254.169.254 (Metadata)</text>

  <rect x="538" y="328" width="437" height="68" class="box-dark"/>
  <text x="756" y="354" text-anchor="middle" class="mono-blue">3. Проверка прямо в DialContext + запрет редиректов</text>
  <text x="756" y="376" text-anchor="middle" class="label">Исключает DNS Rebinding (TOCTOU между Lookup и Dial)</text>
'''
    },
    {
        "dir": M6, "filename": "os-root-vs-lstat-toctou.svg",
        "title": "PATH TRAVERSAL: УЯЗВИМЫЙ OS.LSTAT ПРОТИВ GO 1.24 OS.OPENROOT",
        "subtitle": "Почему os.Lstat проверяет только хвост пути и как os.Root удерживает открытый дескриптор каталога",
        "caption": "Обход проверки os.Lstat через промежуточный симлинк и изоляция на уровне дескрипторов ядра через os.OpenRoot (Go 1.24)",
        "alt": "Сравнение уязвимого os.Lstat с защищённой песочницей os.OpenRoot в Go 1.24",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-warm"/>
  <text x="274" y="128" text-anchor="middle" class="mono-orange">Уязвимость os.Lstat + TOCTOU</text>
  <rect x="66" y="152" width="416" height="68" class="box"/>
  <text x="274" y="178" text-anchor="middle" class="mono-bold">Запрос: snaps/sub_link/shadow</text>
  <text x="274" y="200" text-anchor="middle" class="label">sub_link — симлинк на /etc, а shadow — обычный файл</text>
  <rect x="66" y="236" width="416" height="72" class="box"/>
  <text x="274" y="262" text-anchor="middle" class="mono-orange">os.Lstat(".../sub_link/shadow") → НЕ симлинк!</text>
  <text x="274" y="284" text-anchor="middle" class="label">Бит ModeSymlink проверяется только для последнего элемента</text>
  <rect x="66" y="324" width="416" height="72" class="box-dark"/>
  <text x="274" y="350" text-anchor="middle" class="mono-bold">+ Окно гонки (TOCTOU)</text>
  <text x="274" y="372" text-anchor="middle" class="label">Файл могут подменить на симлинк до вызова Open()</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="128" text-anchor="middle" class="mono-blue">Go 1.24: os.OpenRoot(dir) (step06)</text>
  <rect x="556" y="152" width="418" height="68" class="box"/>
  <text x="765" y="178" text-anchor="middle" class="mono-blue">root, err := os.OpenRoot("/var/lib/raftkv/snaps")</text>
  <text x="765" y="200" text-anchor="middle" class="label">Удерживает dirfd открытым в памяти процесса</text>
  <rect x="556" y="236" width="418" height="72" class="box"/>
  <text x="765" y="262" text-anchor="middle" class="mono-bold">f, err := root.Open(name)</text>
  <text x="765" y="284" text-anchor="middle" class="label">Ядро (openat2 / O_NOFOLLOW) шагает по компонентам</text>
  <rect x="556" y="324" width="418" height="72" class="box-dark"/>
  <text x="765" y="350" text-anchor="middle" class="mono-blue">Итог: побег ".." и симлинки → ошибка ОС</text>
  <text x="765" y="372" text-anchor="middle" class="label">Кроссплатформенно (Linux, macOS, Windows) в stdlib</text>
'''
    },
    {
        "dir": M6, "filename": "antireplay-hmac-before-nonce.svg",
        "title": "ANTI-REPLAY: ПОРЯДОК ПРОВЕРКИ HMAC-ПОДПИСИ И NONCE",
        "subtitle": "Почему запись nonce в Redis до проверки подписи открывает DoS по памяти (Кандидат 4 M17)",
        "caption": "Правильный конвейер AntiReplayMiddleware (project/step06/appsec.go): время → hex.DecodeString + HMAC → резервирование nonce",
        "alt": "Конвейер защиты от повторных атак с проверкой HMAC до записи nonce в хранилище",
        "body": '''
  <rect x="42" y="102" width="215" height="210" rx="6" class="box"/>
  <text x="149" y="132" text-anchor="middle" class="mono-bold">Входящий запрос</text>
  <text x="149" y="168" text-anchor="middle" class="mono-sm">X-Timestamp</text>
  <text x="149" y="192" text-anchor="middle" class="mono-sm">X-Nonce</text>
  <text x="149" y="216" text-anchor="middle" class="mono-sm">X-Signature (hex)</text>
  <text x="149" y="260" text-anchor="middle" class="label">Prefix API-ключа:</text>
  <text x="149" y="280" text-anchor="middle" class="mono-sm">sk_live_&lt;id&gt;_&lt;sec&gt;</text>

  <line x1="257" y1="205" x2="292" y2="205" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="297" y="102" width="210" height="210" rx="6" class="box-dark"/>
  <text x="402" y="132" text-anchor="middle" class="mono-bold">1. Окно времени</text>
  <text x="402" y="166" text-anchor="middle" class="mono-sm">|now - ts| &lt;= window</text>
  <text x="402" y="200" text-anchor="middle" class="label">0 обращений к БД/Redis</text>
  <text x="402" y="232" text-anchor="middle" class="label">Отсекает старые</text>
  <text x="402" y="252" text-anchor="middle" class="label">перехваченные пакеты</text>

  <line x1="507" y1="205" x2="542" y2="205" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="547" y="102" width="220" height="210" rx="6" class="box-accent"/>
  <text x="657" y="132" text-anchor="middle" class="mono-blue">2. HMAC ДО Nonce!</text>
  <text x="657" y="166" text-anchor="middle" class="mono-sm">sig := hex.Decode(hdr)</text>
  <text x="657" y="190" text-anchor="middle" class="mono-sm">hmac.Equal(sig, want)</text>
  <text x="657" y="224" text-anchor="middle" class="label">Сырой байт ≠ hex-строка!</text>
  <text x="657" y="252" text-anchor="middle" class="label">Мусорный запрос не</text>
  <text x="657" y="272" text-anchor="middle" class="label">сожжёт чужой nonce</text>

  <line x1="767" y1="205" x2="802" y2="205" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="807" y="102" width="191" height="210" rx="6" class="box-warm"/>
  <text x="902" y="132" text-anchor="middle" class="mono-orange">3. Store.Claim</text>
  <text x="902" y="166" text-anchor="middle" class="mono-sm">SET nonce NX EX</text>
  <text x="902" y="200" text-anchor="middle" class="label">Если уже занят →</text>
  <text x="902" y="222" text-anchor="middle" class="mono-orange">409 Conflict</text>
  <text x="902" y="260" text-anchor="middle" class="label">Только аутентичные</text>
  <text x="902" y="280" text-anchor="middle" class="label">пишут в память</text>

  <rect x="42" y="334" width="956" height="82" rx="6" class="box"/>
  <text x="520" y="366" text-anchor="middle" class="mono-bold">Если поменять шаги 2 и 3 местами: любой анонимный бот забьёт память Redis мусорными nonce (Unauthenticated Exhaustion)</text>
  <text x="520" y="392" text-anchor="middle" class="label">А перехватив легитимный nonce с битой подписью, злоумышленник заблокирует реального клиента.</text>
'''
    },
    {
        "dir": M6, "filename": "secrets-mmap-vs-mlock-aliasing.svg",
        "title": "ХРАНЕНИЕ КЛЮЧЕЙ В ПАМЯТИ: ALIASING MLOCK И SECRETSTRING",
        "subtitle": "Почему mlock поверх 32-байтовых срезов в куче Go опасен, зачем нужен mmap и как работает slog.LogValuer",
        "caption": "Страничный алиасинг 4 КБ при вызове mlock/munlock в спане аллокатора Go против изолированных страниц mmap и SecretString",
        "alt": "Схема страничного алиасинга mlock на куче Go и маскирования секретов через SecretString",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-warm"/>
  <text x="274" y="128" text-anchor="middle" class="mono-orange">mlock/munlock поверх make([]byte, 32)</text>
  <rect x="68" y="154" width="412" height="120" class="box"/>
  <text x="274" y="180" text-anchor="middle" class="mono-bold">Одна 4 КБ страница ОС (спан кучи Go)</text>
  <rect x="88" y="198" width="175" height="52" class="box-accent"/><text x="175" y="229" text-anchor="middle" class="mono-sm">Secret b1 (32 B)</text>
  <rect x="282" y="198" width="175" height="52" class="box-warm"/><text x="369" y="229" text-anchor="middle" class="mono-sm">Secret b2 (32 B)</text>
  <rect x="68" y="292" width="412" height="104" class="box-dark"/>
  <text x="274" y="320" text-anchor="middle" class="mono-orange">b1.Wipe() → syscall.Munlock(b1)</text>
  <text x="274" y="344" text-anchor="middle" class="label">Ядро снимает блокировку со ВСЕЙ 4 КБ страницы —</text>
  <text x="274" y="364" text-anchor="middle" class="label">ключ b2 внезапно может уехать в swap на диск!</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="128" text-anchor="middle" class="mono-blue">Изоляция mmap + Маскирование в slog</text>
  <rect x="556" y="154" width="418" height="100" class="box"/>
  <text x="765" y="180" text-anchor="middle" class="mono-blue">Отдельные страницы через unix.Mmap</text>
  <text x="765" y="202" text-anchor="middle" class="label">MADV_DONTDUMP + Mlock на 4096 B, а не спан Go;</text>
  <text x="765" y="222" text-anchor="middle" class="label">KeepAlive не гарантирует запрет DSE — это финализаторы</text>

  <rect x="556" y="272" width="418" height="124" class="box"/>
  <text x="765" y="298" text-anchor="middle" class="mono-bold">SecretString в Go (step06/appsec.go)</text>
  <text x="765" y="322" text-anchor="middle" class="mono-sm">String() + MarshalJSON() + LogValue()</text>
  <text x="765" y="346" text-anchor="middle" class="label">Без LogValue() вызов slog.Info("...", "k", s)</text>
  <text x="765" y="366" text-anchor="middle" class="label">игнорирует String() и печатает пароль в JSON!</text>
'''
    },
    # --- МОДУЛЬ 7 ---
    {
        "dir": M7, "filename": "prometheus-tsdb-cardinality-explosion.svg",
        "title": "КАРДИНАЛЬНОСТЬ МЕТРИК PROMETHEUS: R.URL.PATH ПРОТИВ R.PATTERN",
        "subtitle": "Как одна ненормализованная метка path или user_id сжигает память TSDB и почему спасает r.Pattern (Go 1.22+)",
        "caption": "Рост числа временных рядов в памяти TSDB от сырых путей URL и стабилизация кардинальности через r.Pattern",
        "alt": "Сравнение взрыва кардинальности TSDB при использовании r.URL.Path и нормализации через r.Pattern",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-warm"/>
  <text x="274" y="128" text-anchor="middle" class="mono-orange">Антипаттерн: WithLabelValues(r.URL.Path)</text>
  <rect x="68" y="152" width="412" height="118" class="box"/>
  <text x="86" y="180" class="mono-sm">http_requests_total&#123;path="/kv/user-1"&#125;</text>
  <text x="86" y="202" class="mono-sm">http_requests_total&#123;path="/kv/user-2"&#125;</text>
  <text x="86" y="224" class="mono-sm">http_requests_total&#123;path="/wp-login.php?..."&#125;</text>
  <text x="86" y="248" class="mono-orange">→ 1 000 000 рядов × ~3 КБ = ~3 ГБ RAM в TSDB!</text>
  <rect x="68" y="286" width="412" height="110" class="box-dark"/>
  <text x="274" y="314" text-anchor="middle" class="mono-bold">То же при метке version в Histogram</text>
  <text x="274" y="338" text-anchor="middle" class="label">Каждый релиз умножает бакеты (12×N) на новую серию.</text>
  <text x="274" y="358" text-anchor="middle" class="label">Используйте app_build_info&#123;version&#125; + group_left</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="128" text-anchor="middle" class="mono-blue">Канон Go 1.24: r.Pattern (step07)</text>
  <rect x="556" y="152" width="418" height="118" class="box"/>
  <text x="576" y="180" class="mono-sm">mux.HandleFunc("GET /kv/&#123;key&#125;", h)</text>
  <text x="576" y="206" class="mono-blue">pat := r.Pattern // "GET /kv/&#123;key&#125;"</text>
  <text x="576" y="230" class="mono-sm">if pat == "" &#123; pat = "unmatched" &#125;</text>
  <text x="576" y="252" class="label">Боты со сканерами схлопываются в 1 серию unmatched</text>

  <rect x="556" y="286" width="418" height="110" class="box"/>
  <text x="765" y="314" text-anchor="middle" class="mono-bold">StatusRecorder с Unwrap() http.ResponseWriter</text>
  <text x="765" y="338" text-anchor="middle" class="label">Перехватывает первый WriteHeader, но не ломает</text>
  <text x="765" y="358" text-anchor="middle" class="label">http.ResponseController.Flush() и Hijacker (SSE/WS)</text>
'''
    },
    {
        "dir": M7, "filename": "grafana-slo-burn-rate-panel.svg",
        "title": "ДАШБОРД GRAFANA: ERROR BUDGET И BURN RATE 14.4 (2% ЗА ЧАС)",
        "subtitle": "Точная математика Google SRE Workbook: 30-дневный SLO 99.9% (720 ч) и Multi-window Burn Rate",
        "caption": "Визуализация панели Grafana/SLO: остаток бюджета ошибок, порог Burn Rate 14.4 (2%/час) и корректный SLI без 4xx",
        "alt": "Макет панели Grafana с графиками Error Budget и Multi-window Burn Rate 14.4",
        "body": '''
  <rect x="42" y="98" width="956" height="320" rx="6" class="box"/>
  <rect x="60" y="116" width="290" height="82" rx="4" class="box-accent"/>
  <text x="205" y="142" text-anchor="middle" class="label">SLI Availability (30d Target 99.9%)</text>
  <text x="205" y="176" text-anchor="middle" class="mono-blue">99.92% (Budget: 0.1% = 43.2m)</text>

  <rect x="372" y="116" width="305" height="82" rx="4" class="box-warm"/>
  <text x="524" y="142" text-anchor="middle" class="label">Текущий Burn Rate (5m &amp; 1h)</text>
  <text x="524" y="176" text-anchor="middle" class="mono-orange">14.4x → 2.0% / час (сгорит за 50 ч)</text>

  <rect x="698" y="116" width="280" height="82" rx="4" class="box-dark"/>
  <text x="838" y="142" text-anchor="middle" class="label">Правильный PromQL-селектор</text>
  <text x="838" y="172" text-anchor="middle" class="mono-sm">status=~"[23].." (без 4xx!)</text>

  <rect x="60" y="214" width="580" height="186" rx="4" class="box-dark"/>
  <text x="80" y="238" class="mono-bold">График выжигания бюджета (Error Budget Remaining %)</text>
  <line x1="95" y1="365" x2="610" y2="365" class="line"/>
  <line x1="95" y1="255" x2="95" y2="365" class="line"/>
  <polyline points="95,265 230,270 330,274 420,310 510,348 600,362" class="line-orange"/>
  <line x1="95" y1="295" x2="610" y2="295" class="line-dash"/>
  <text x="485" y="288" class="mono-sm">Порог 14.4 (2%/ч)</text>
  <text x="95" y="384" class="mono-sm">0h</text>
  <text x="330" y="384" class="mono-sm">Инцидент (5m &amp; 1h &gt; 14.4)</text>
  <text x="575" y="384" class="mono-sm">50h</text>

  <rect x="660" y="214" width="318" height="186" rx="4" class="box"/>
  <text x="819" y="242" text-anchor="middle" class="mono-bold">Таблица Burn Rate (720h)</text>
  <text x="678" y="274" class="mono-sm">BR = 1.0  → 0.139%/ч (30 дней)</text>
  <text x="678" y="302" class="mono-orange">BR = 14.4 → 2.000%/ч (50 ч)</text>
  <text x="678" y="330" class="mono-sm">BR = 36.0 → 5.000%/ч (20 ч)</text>
  <text x="678" y="362" class="label">Долгие окна (7d/30d) считать</text>
  <text x="678" y="382" class="label">только через Recording Rules</text>
'''
    },
    {
        "dir": M7, "filename": "slog-pipeline-eager-replaceattr.svg",
        "title": "ПАЙПЛАЙН LOG/SLOG: EAGER-ВЫЧИСЛЕНИЕ АРГУМЕНТОВ И REPLACEATTR",
        "subtitle": "Почему slog.Debug(..., heavy()) всё равно вызывает heavy() и почему r.AddAttrs не прячет пароли",
        "caption": "Корректная обработка уровней, ленивого форматирования через LogValuer/Enabled и редактирования секретов ReplaceAttr",
        "alt": "Схема этапов выполнения log/slog от вызова аргументов до ReplaceAttr",
        "body": '''
  <rect x="42" y="102" width="285" height="312" rx="6" class="box-warm"/>
  <text x="184" y="132" text-anchor="middle" class="mono-orange">1. До входа в slog.Debug</text>
  <rect x="64" y="156" width="241" height="96" class="box"/>
  <text x="184" y="182" text-anchor="middle" class="mono-sm">slog.Debug("x", "d", heavy())</text>
  <text x="184" y="206" text-anchor="middle" class="label">Go ВСЕГДА вычисляет</text>
  <text x="184" y="226" text-anchor="middle" class="label">аргументы до вызова!</text>
  <rect x="64" y="270" width="241" height="122" class="box-accent"/>
  <text x="184" y="296" text-anchor="middle" class="mono-blue">Настоящая ленивость:</text>
  <text x="184" y="320" text-anchor="middle" class="mono-sm">if log.Enabled(ctx, Debug)</text>
  <text x="184" y="344" text-anchor="middle" class="mono-sm">или тип slog.LogValuer</text>
  <text x="184" y="368" text-anchor="middle" class="label">(вызовется только при True)</text>

  <line x1="327" y1="258" x2="365" y2="258" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="370" y="102" width="305" height="312" rx="6" class="box"/>
  <text x="522" y="132" text-anchor="middle" class="mono-bold">2. Маскирование секретов</text>
  <rect x="392" y="156" width="261" height="106" class="box-warm"/>
  <text x="522" y="182" text-anchor="middle" class="mono-orange">БАГ r.AddAttrs():</text>
  <text x="522" y="204" text-anchor="middle" class="mono-sm">"password":"raw",</text>
  <text x="522" y="224" text-anchor="middle" class="mono-sm">"password":"***"</text>
  <text x="522" y="246" text-anchor="middle" class="label">Добавляет дубль, оставляя raw!</text>
  <rect x="392" y="278" width="261" height="114" class="box-accent"/>
  <text x="522" y="304" text-anchor="middle" class="mono-blue">ReplaceAttr (step06):</text>
  <text x="522" y="328" text-anchor="middle" class="label">Заменяет атрибут до</text>
  <text x="522" y="348" text-anchor="middle" class="label">сериализации в JSON-поток</text>
  <text x="522" y="370" text-anchor="middle" class="mono-sm">"password":"***REDACTED***"</text>

  <line x1="675" y1="258" x2="713" y2="258" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="718" y="102" width="280" height="312" rx="6" class="box-dark"/>
  <text x="858" y="132" text-anchor="middle" class="mono-bold">3. Контракт Handler</text>
  <text x="742" y="176" class="mono-sm">• Enabled(ctx, level)</text>
  <text x="742" y="202" class="mono-sm">• Handle(ctx, record)</text>
  <text x="742" y="228" class="mono-sm">• WithAttrs(attrs)</text>
  <text x="742" y="254" class="mono-sm">• WithGroup(name)</text>
  <text x="742" y="294" class="label">Нет slog.HandlerFunc!</text>
  <text x="742" y="316" class="label">Нет logger.Handler().Sync()!</text>
  <text x="742" y="354" class="mono-blue">TraceLogHandler клонирует</text>
  <text x="742" y="374" class="mono-blue">record и пишет trace_id</text>
'''
    },
    {
        "dir": M7, "filename": "jaeger-otel-waterfall-links.svg",
        "title": "JAEGER / TEMPO: ВОДОПАД ТРЕЙСА, SETSTATUS(ERROR) И TRACE.LINK",
        "subtitle": "Почему одного span.RecordError недостаточно для красного статуса в UI и как связать фонового воркера через Link",
        "caption": "Диаграмма-водопад распределённого трейса OpenTelemetry (SemConv v1.26+) с фиксацией ошибки и асинхронной связью trace.Link",
        "alt": "Водопад трейса в стиле Jaeger/Grafana Tempo с дочерними спанами, ошибкой SetStatus и связью trace.Link",
        "body": '''
  <rect x="42" y="98" width="956" height="320" rx="6" class="box"/>
  <rect x="58" y="114" width="924" height="34" class="box-dark"/>
  <text x="76" y="136" class="mono-sm">TraceID: 208591f754312b937f655c7f5e925934  |  0 ms ────────── 25 ms ────────── 50 ms ────────── 75 ms</text>

  <text x="70" y="178" class="mono-bold">PUT /kv/&#123;key&#125;</text>
  <rect x="260" y="160" width="690" height="24" rx="3" class="box-accent"/>
  <text x="605" y="177" text-anchor="middle" class="mono-sm">http.request.method=PUT · http.response.status_code=503 (SemConv v1.26+)</text>

  <text x="90" y="220" class="mono-sm">└─ auth.VerifyJWT</text>
  <rect x="280" y="202" width="120" height="24" rx="3" class="box-dark"/>
  <text x="340" y="219" text-anchor="middle" class="mono-sm">3.2 ms OK</text>

  <text x="90" y="262" class="mono-orange">└─ raft.Put (n1 → n2,n3)</text>
  <rect x="415" y="244" width="440" height="24" rx="3" class="box-warm"/>
  <text x="635" y="261" text-anchor="middle" class="mono-orange">RecordError(err) + SetStatus(codes.Error, "quorum timeout")</text>

  <line x1="855" y1="268" x2="720" y2="314" class="line-orange" marker-end="url(#arrowOrange)"/>
  <text x="90" y="330" class="mono-blue">async.AuditJob (Новый Span)</text>
  <rect x="480" y="312" width="420" height="26" rx="3" class="box-accent"/>
  <text x="690" y="330" text-anchor="middle" class="mono-blue">context.WithoutCancel + trace.WithLinks(Link&#123;ParentSpanCtx&#125;)</text>

  <rect x="58" y="356" width="924" height="46" rx="4" class="box-dark"/>
  <text x="76" y="384" class="label">Без SetStatus(codes.Error) спан остаётся зелёным! А без trace.Link/WithoutCancel фоновый воркер либо рвётся, либо плодит обрывки</text>
'''
    },
    # --- МОДУЛЬ 8 ---
    {
        "dir": M8, "filename": "async-slog-drain-and-panic.svg",
        "title": "ASYNCLOGHANDLER: ПОЛНЫЙ КОНТРАКТ, ДРЕНАЖ И ПЕРЕХВАТ ПАНИК",
        "subtitle": "Защита предсмертных логов при Shutdown() и склейка стектрейсов паник вместо многострочного мусора в stderr",
        "caption": "Архитектура AsyncLogHandler с queuedLog{handler, rec}, гарантированным сбросом батча и PanicRecoveryMiddleware",
        "alt": "Схема работы AsyncLogHandler с сохранением WithAttrs, дренажем буфера и перехватом паник в slog",
        "body": '''
  <rect x="42" y="102" width="305" height="314" rx="6" class="box-warm"/>
  <text x="194" y="132" text-anchor="middle" class="mono-orange">Опасности наивного логгера</text>
  <rect x="64" y="156" width="260" height="72" class="box"/>
  <text x="194" y="182" text-anchor="middle" class="mono-bold">1. Выход по &lt;-ctx.Done()</text>
  <text x="194" y="204" text-anchor="middle" class="label">Теряет до 1024 логов в канале + пачку</text>
  <rect x="64" y="242" width="260" height="72" class="box"/>
  <text x="194" y="268" text-anchor="middle" class="mono-bold">2. return h в WithAttrs()</text>
  <text x="194" y="290" text-anchor="middle" class="label">Удаляет поля logger.With("service",...)</text>
  <rect x="64" y="328" width="260" height="70" class="box"/>
  <text x="194" y="354" text-anchor="middle" class="mono-bold">3. Непойманная panic</text>
  <text x="194" y="376" text-anchor="middle" class="label">Пишет сырой текст в stderr (FD 2)</text>

  <line x1="347" y1="258" x2="395" y2="258" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="400" y="102" width="598" height="314" rx="6" class="box-accent"/>
  <text x="699" y="132" text-anchor="middle" class="mono-blue">Надёжный стек (project/step07/observability.go)</text>
  <rect x="424" y="154" width="550" height="72" class="box"/>
  <text x="699" y="180" text-anchor="middle" class="mono-bold">PanicRecoveryMiddleware: recover() + debug.Stack()</text>
  <text x="699" y="202" text-anchor="middle" class="label">Пишет одну JSON-запись в slog.ErrorContext (stack=..., trace_id=...)</text>

  <rect x="424" y="240" width="550" height="72" class="box"/>
  <text x="699" y="266" text-anchor="middle" class="mono-blue">queuedLog&#123;handler: h.inner, rec: r.Clone()&#125;</text>
  <text x="699" y="288" text-anchor="middle" class="label">Каждый дочерний WithAttrs / WithGroup сохраняет свои атрибуты</text>

  <rect x="424" y="326" width="550" height="72" class="box-dark"/>
  <text x="699" y="352" text-anchor="middle" class="mono-bold">Shutdown(): set closed=true → close(ch) → flush() → wg.Wait()</text>
  <text x="699" y="374" text-anchor="middle" class="label">Гарантированно дописывает весь канал и последний неполный батч</text>
'''
    },
    {
        "dir": M8, "filename": "alert-multiwindow-gc-bounds.svg",
        "title": "АЛЕРТЫ БЕЗ ШУМА: MULTI-WINDOW BURN RATE И ГРАНИЦЫ GC STW",
        "subtitle": "Почему rate(go_gc_duration_seconds_sum[5m]) физически не может превысить 1.0 и как фильтровать спайки",
        "caption": "Сочетание короткого и длинного окна в Multi-window Burn Rate и физическая шкала метрики пауз GC (alerts.yml)",
        "alt": "Схема логики Multi-window Burn Rate алертов и диапазона значений метрики GC пауз",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-accent"/>
  <text x="274" y="128" text-anchor="middle" class="mono-blue">Multi-Window Gate (5m AND 1h)</text>
  <rect x="68" y="154" width="412" height="74" class="box"/>
  <text x="274" y="180" text-anchor="middle" class="mono-bold">Окно 1: ratio5m &gt; 14.4 * budget (1.44%)</text>
  <text x="274" y="202" text-anchor="middle" class="label">Быстрая реакция: алерт сразу замолкает после починки!</text>
  <rect x="68" y="244" width="412" height="74" class="box"/>
  <text x="274" y="270" text-anchor="middle" class="mono-bold">Окно 2: ratio1h &gt; 14.4 * budget</text>
  <text x="274" y="292" text-anchor="middle" class="label">Отсекает случайный 30-секундный всплеск (нет шума)</text>
  <rect x="68" y="334" width="412" height="62" class="box-dark"/>
  <text x="274" y="362" text-anchor="middle" class="mono-blue">Page только когда ОБА окна &gt; 14.4</text>
  <text x="274" y="382" text-anchor="middle" class="label">Вся настройка — в project/deploy/observability/alerts.yml</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-warm"/>
  <text x="765" y="128" text-anchor="middle" class="mono-orange">Физика метрики go_gc_duration_seconds_sum</text>
  <rect x="558" y="160" width="414" height="54" class="box"/>
  <text x="765" y="192" text-anchor="middle" class="mono-sm">Шкала rate(...[5m]) = сек паузы / 1 сек времени</text>

  <rect x="558" y="232" width="414" height="44" class="box-accent"/>
  <text x="580" y="259" class="mono-blue">[0.00 — 0.01]</text>
  <text x="705" y="259" class="label">Норма (&lt;1% времени в STW)</text>

  <rect x="558" y="286" width="414" height="44" class="box-warm"/>
  <text x="580" y="313" class="mono-orange">&gt; 0.05 (5% STW)</text>
  <text x="735" y="313" class="label">Реальный порог Warning</text>

  <rect x="558" y="340" width="414" height="56" class="box-dark"/>
  <text x="765" y="364" text-anchor="middle" class="mono-bold">Физический предел = 1.0 (100% заморозка)</text>
  <text x="765" y="384" text-anchor="middle" class="mono-orange">Порог &gt; 10 невозможен и не сработает НИКОГДА!</text>
'''
    },
    {
        "dir": M8, "filename": "k8s-cgroups-gomemlimit-oom.svg",
        "title": "ПАМЯТЬ GO В КОНТЕЙНЕРЕ: ПОЧЕМУ БЕЗ GOMEMLIMIT ПРИХОДИТ OOMKILLER",
        "subtitle": "Go 1.24 не считывает memory.max из cgroups автоматически — нужно задать GOMEMLIMIT или automemlimit",
        "caption": "Поведение сборщика мусора Go 1.24 под жёстким лимитом cgroup v2: удвоение кучи по GOGC=100 против мягкого потолка GOMEMLIMIT",
        "alt": "График роста кучи Go под GOGC=100 до OOMKilled 137 и стабилизации при заданном GOMEMLIMIT",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-warm"/>
  <text x="274" y="128" text-anchor="middle" class="mono-orange">Только GOGC=100 (без GOMEMLIMIT)</text>
  <line x1="75" y1="325" x2="475" y2="325" class="line"/>
  <line x1="75" y1="165" x2="75" y2="325" class="line"/>
  <line x1="75" y1="210" x2="475" y2="210" class="line-orange"/>
  <text x="360" y="202" class="mono-orange">cgroup memory.max = 512 MiB</text>
  <polyline points="80,295 160,255 240,240 310,185" class="line-orange"/>
  <circle cx="310" cy="185" r="7" fill="#c2410c"/>
  <text x="325" y="182" class="mono-orange">SIGKILL (Exit 137)</text>
  <text x="274" y="356" text-anchor="middle" class="label">Живая куча 300 MiB → цель GC = 600 MiB &gt; 512 MiB</text>
  <text x="274" y="378" class="label">Go 1.24 НЕ читает cgroup memory.max сам!</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="128" text-anchor="middle" class="mono-blue">Явный GOMEMLIMIT=420MiB / automemlimit</text>
  <line x1="565" y1="325" x2="965" y2="325" class="line"/>
  <line x1="565" y1="165" x2="565" y2="325" class="line"/>
  <line x1="565" y1="210" x2="965" y2="210" class="line-orange"/>
  <line x1="565" y1="240" x2="965" y2="240" class="line-blue"/>
  <text x="840" y="232" class="mono-blue">GOMEMLIMIT = 420 MiB</text>
  <polyline points="570,295 650,255 720,248 800,245 890,246 955,244" class="line-blue"/>
  <text x="765" y="356" text-anchor="middle" class="label">GC учащается у мягкой границы 420 MiB</text>
  <text x="765" y="378" text-anchor="middle" class="label">Против CFS CPU Throttling — GOMAXPROCS/automaxprocs</text>
'''
    },
    {
        "dir": M8, "filename": "production-triage-kubectl-debug.svg",
        "title": "ТРАБЛШУТИНГ DISTROLESS В KUBERNETES: KUBECTL DEBUG И --PREVIOUS",
        "subtitle": "Почему kubectl exec -- kill не работает без shell и как правильно доставать предсмертные дампы",
        "caption": "Диагностика защищённого distroless-пода в Kubernetes через эфемерный контейнер kubectl debug и флаг --previous",
        "alt": "Схема отладки distroless-пода через kubectl debug с общим PID namespace и kubectl logs --previous",
        "body": '''
  <rect x="42" y="102" width="445" height="312" rx="6" class="box-warm"/>
  <text x="264" y="132" text-anchor="middle" class="mono-orange">Что НЕ сработает в distroless / scratch</text>
  <rect x="65" y="156" width="398" height="72" class="box"/>
  <text x="264" y="184" text-anchor="middle" class="mono-sm">kubectl exec pod -- kill -SIGQUIT 1</text>
  <text x="264" y="208" text-anchor="middle" class="mono-orange">executable file not found in $PATH</text>
  <rect x="65" y="246" width="398" height="140" class="box-dark"/>
  <text x="264" y="274" text-anchor="middle" class="mono-bold">Ловушка после рестарта (CrashLoopBackOff)</text>
  <text x="264" y="298" text-anchor="middle" class="mono-sm">kubectl logs pod-name</text>
  <text x="264" y="322" text-anchor="middle" class="label">Показывает логи УЖЕ НОВОГО контейнера!</text>
  <text x="264" y="346" text-anchor="middle" class="mono-blue">Нужно: kubectl logs pod-name --previous</text>

  <rect x="515" y="102" width="483" height="312" rx="6" class="box-accent"/>
  <text x="756" y="132" text-anchor="middle" class="mono-blue">Рабочий протокол расследования SRE</text>
  <rect x="540" y="154" width="433" height="72" class="box"/>
  <text x="756" y="180" text-anchor="middle" class="mono-bold">1. Изоляция: /readyz = 503 (step08/runtime.go)</text>
  <text x="756" y="202" text-anchor="middle" class="label">Снять боевую нагрузку до снятия тяжёлого heap/trace pprof</text>
  <rect x="540" y="240" width="433" height="76" class="box"/>
  <text x="756" y="266" text-anchor="middle" class="mono-blue">2. kubectl debug -it pod --target=raftkv --image=busybox</text>
  <text x="756" y="288" text-anchor="middle" class="label">Общий PID namespace: доступ к /proc/1, ss, tcpdump, strace</text>
  <rect x="540" y="330" width="433" height="66" class="box-dark"/>
  <text x="756" y="356" text-anchor="middle" class="mono-bold">3. pprof + bpftrace (eBPF без модификации бинарника)</text>
  <text x="756" y="376" text-anchor="middle" class="label">Нативный стектрейс при -s -w сохраняется в pclntab</text>
'''
    },
    # --- МОДУЛЬ 9 ---
    {
        "dir": M9, "filename": "linux-signals-gsignal-sigdfl.svg",
        "title": "СИГНАЛЫ POSIX В GO: GSIGNAL, SIGALTSTACK И КОДЫ ВЫХОДА 130 / 143",
        "subtitle": "Почему необработанный SIGTERM завершает процесс с кодом 143 (не os.Exit(2)) и чем gsignal отличается от горутины",
        "caption": "Путь доставки сигнала от ядра Linux к псевдо-дескриптору gsignal на sigaltstack и сброс в SIG_DFL при отсутствии signal.Notify",
        "alt": "Схема доставки сигналов POSIX в рантайм Go через sigaltstack, gsignal и SIG_DFL",
        "body": '''
  <rect x="42" y="102" width="235" height="312" rx="6" class="box-dark"/>
  <text x="159" y="132" text-anchor="middle" class="mono-bold">Ядро Linux</text>
  <rect x="64" y="160" width="191" height="80" class="box-warm"/>
  <text x="159" y="190" text-anchor="middle" class="mono-orange">SIGINT (2) / SIGTERM (15)</text>
  <text x="159" y="214" text-anchor="middle" class="label">Доставляется потоку M</text>
  <rect x="64" y="262" width="191" height="128" class="box"/>
  <text x="159" y="290" text-anchor="middle" class="mono-bold">syscall.Setuid (Go 1.16+)</text>
  <text x="159" y="314" text-anchor="middle" class="label">AllThreadsSyscall (SIGSETXID)</text>
  <text x="159" y="336" text-anchor="middle" class="label">меняет UID на ВСЕХ M сразу</text>

  <line x1="277" y1="200" x2="322" y2="200" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="327" y="102" width="320" height="312" rx="6" class="box-accent"/>
  <text x="487" y="132" text-anchor="middle" class="mono-blue">Рантайм Go (sighandler)</text>
  <rect x="350" y="156" width="274" height="92" class="box"/>
  <text x="487" y="182" text-anchor="middle" class="mono-bold">gsignal на sigaltstack(2)</text>
  <text x="487" y="204" text-anchor="middle" class="label">Служебный стек C/asm-обработчика,</text>
  <text x="487" y="224" text-anchor="middle" class="label">НЕ планируемая горутина в runqueue!</text>
  <rect x="350" y="268" width="274" height="122" class="box-dark"/>
  <text x="487" y="294" text-anchor="middle" class="mono-bold">Есть подписка NotifyContext?</text>
  <text x="487" y="320" text-anchor="middle" class="mono-blue">ДА → отмена ctx (Graceful)</text>
  <text x="487" y="346" text-anchor="middle" class="mono-orange">НЕТ → сброс в SIG_DFL + raise()</text>

  <line x1="647" y1="335" x2="692" y2="335" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="697" y="102" width="301" height="312" rx="6" class="box"/>
  <text x="847" y="132" text-anchor="middle" class="mono-bold">Код завершения в Bash / K8s</text>
  <rect x="720" y="160" width="255" height="72" class="box-warm"/>
  <text x="847" y="186" text-anchor="middle" class="mono-orange">128 + 2 = 130 (SIGINT)</text>
  <text x="847" y="208" text-anchor="middle" class="label">Убит ядром по сигналу</text>
  <rect x="720" y="248" width="255" height="72" class="box-warm"/>
  <text x="847" y="274" text-anchor="middle" class="mono-orange">128 + 15 = 143 (SIGTERM)</text>
  <text x="847" y="296" text-anchor="middle" class="label">Никакого os.Exit(2)!</text>
  <text x="847" y="356" text-anchor="middle" class="label">Код 2 в Go — только паника</text>
  <text x="847" y="376" text-anchor="middle" class="label">рантайма или flag.ExitOnError</text>
'''
    },
    {
        "dir": M9, "filename": "netpoller-epoll-vs-hchan.svg",
        "title": "NETPOLLER (EPOLL) ДЛЯ СОКЕТОВ ПРОТИВ HCHAN ДЛЯ КАНАЛОВ GO",
        "subtitle": "Почему каналы никогда не используют epoll и как диск (blocking syscall) увеличивает число потоков ОС M",
        "caption": "Разделение путей ожидания в Go: сетевые сокеты через epoll/netpoller, каналы через чистую память hchan и диск через handoffp",
        "alt": "Схема работы Netpoller epoll для сокетов, структуры hchan для каналов и потоков ОС при дисковом вводе-выводе",
        "body": '''
  <rect x="42" y="98" width="300" height="320" rx="6" class="box-accent"/>
  <text x="192" y="128" text-anchor="middle" class="mono-blue">1. Сетевой сокет (net/http)</text>
  <rect x="64" y="154" width="256" height="72" class="box"/>
  <text x="192" y="180" text-anchor="middle" class="mono-bold">EAGAIN на read(fd)</text>
  <text x="192" y="202" text-anchor="middle" class="label">Регистрация fd в epoll_ctl</text>
  <rect x="64" y="242" width="256" height="74" class="box"/>
  <text x="192" y="268" text-anchor="middle" class="mono-blue">Netpoller + gopark()</text>
  <text x="192" y="290" text-anchor="middle" class="label">Поток M НЕ блокируется</text>
  <text x="192" y="356" text-anchor="middle" class="label">Держит 100k сокетов на N=GOMAXPROCS</text>

  <rect x="370" y="98" width="300" height="320" rx="6" class="box-warm"/>
  <text x="520" y="128" text-anchor="middle" class="mono-orange">2. Канал Go (runtime/chan.go)</text>
  <rect x="392" y="154" width="256" height="72" class="box"/>
  <text x="520" y="180" text-anchor="middle" class="mono-bold">hchan: lock + buf + recvq/sendq</text>
  <text x="520" y="202" text-anchor="middle" class="label">Чистая структура в RAM без fd</text>
  <rect x="392" y="242" width="256" height="74" class="box"/>
  <text x="520" y="268" text-anchor="middle" class="mono-orange">НЕТ epoll / НЕТ Netpoller!</text>
  <text x="520" y="290" text-anchor="middle" class="label">Прямой gopark() до send/recv</text>
  <text x="520" y="356" text-anchor="middle" class="label">0 системных вызовов ядра</text>

  <rect x="698" y="98" width="300" height="320" rx="6" class="box-dark"/>
  <text x="848" y="128" text-anchor="middle" class="mono-bold">3. Дисковый I/O (os.File)</text>
  <rect x="720" y="154" width="256" height="72" class="box"/>
  <text x="848" y="180" text-anchor="middle" class="mono-bold">Блокирующий read(2)/fsync(2)</text>
  <text x="848" y="202" text-anchor="middle" class="label">epoll на обычном файле не работает</text>
  <rect x="720" y="242" width="256" height="74" class="box"/>
  <text x="848" y="268" text-anchor="middle" class="mono-bold">handoffp() → новый поток M</text>
  <text x="848" y="290" text-anchor="middle" class="label">Растёт до SetMaxThreads (10 000),</text>
  <text x="848" y="356" text-anchor="middle" class="label">а вовсе не до лимита GOMAXPROCS</text>
'''
    },
    {
        "dir": M9, "filename": "nginx-master-worker-reuseport.svg",
        "title": "NGINX MASTER/WORKER, SO_REUSEPORT И HTTPUTIL.REWRITE",
        "subtitle": "Событийный цикл epoll на worker-процессах, безопасный proxy_next_upstream и перенос Host в r.Host",
        "caption": "Архитектура Nginx (project/deploy/nginx/raftkv.conf) и канонический ReverseProxy на Go через Rewrite вместо Director",
        "alt": "Схема процессов Nginx с SO_REUSEPORT и проксированием к кластеру RaftKV",
        "body": '''
  <rect x="42" y="102" width="305" height="312" rx="6" class="box-dark"/>
  <text x="194" y="132" text-anchor="middle" class="mono-bold">Nginx Master + Workers</text>
  <rect x="64" y="154" width="261" height="58" class="box"/>
  <text x="194" y="180" text-anchor="middle" class="mono-bold">Master (Конфиг `#`, сигналы)</text>
  <text x="194" y="198" text-anchor="middle" class="label">Комментарии `//` сломают `nginx -t`</text>
  <rect x="64" y="228" width="261" height="80" class="box-accent"/>
  <text x="194" y="254" text-anchor="middle" class="mono-blue">SO_REUSEPORT (Linux 4.5+)</text>
  <text x="194" y="274" text-anchor="middle" class="label">Свой listen-сокет у каждого</text>
  <text x="194" y="292" text-anchor="middle" class="label">worker без общей блокировки</text>
  <text x="194" y="352" text-anchor="middle" class="label">TLS 1.3 Termination + limit_req</text>

  <line x1="347" y1="258" x2="395" y2="258" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="400" y="102" width="598" height="312" rx="6" class="box"/>
  <text x="699" y="132" text-anchor="middle" class="mono-bold">Безопасное проксирование в RaftKV</text>
  <rect x="425" y="154" width="548" height="76" class="box-warm"/>
  <text x="699" y="180" text-anchor="middle" class="mono-orange">Опасность proxy_next_upstream non_idempotent</text>
  <text x="699" y="202" text-anchor="middle" class="label">Повтор PUT/POST при таймауте даст дубль без Idempotency-Key (в raftkv.conf отключён)</text>

  <rect x="425" y="246" width="548" height="76" class="box-accent"/>
  <text x="699" y="272" text-anchor="middle" class="mono-blue">В Go: httputil.ReverseProxy.Rewrite (step08/runtime.go)</text>
  <text x="699" y="294" text-anchor="middle" class="label">pr.SetURL(target) + pr.SetXForwarded() (вместо устаревшего Director)</text>

  <rect x="425" y="336" width="548" height="62" class="box-dark"/>
  <text x="699" y="362" text-anchor="middle" class="mono-bold">r.Host вместо r.Header.Get("Host")</text>
  <text x="699" y="382" text-anchor="middle" class="label">net/http переносит входящий Host в поле r.Host и удаляет его из r.Header</text>
'''
    },
    {
        "dir": M9, "filename": "docker-multistage-pie-delve.svg",
        "title": "MULTI-STAGE DOCKER ДЛЯ GO: PIE, PCLNTAB, DISTROLESS И DELVE",
        "subtitle": "Сборка отладчика dlv на этапе builder и отличие distroless (с CA) от чистого scratch (project/deploy/docker/Dockerfile)",
        "caption": "Трёхэтапный Dockerfile: сборка с -buildmode=pie и сохранением pclntab, минимальный runtime distroless и debug-образ с dlv",
        "alt": "Схема многоэтапной сборки Docker-образов Go для продакшена (distroless) и отладки (Delve)",
        "body": '''
  <rect x="42" y="102" width="320" height="312" rx="6" class="box-accent"/>
  <text x="202" y="132" text-anchor="middle" class="mono-blue">Stage 1: builder (golang:1.24)</text>
  <rect x="64" y="156" width="276" height="86" class="box"/>
  <text x="202" y="182" text-anchor="middle" class="mono-bold">go build -buildmode=pie</text>
  <text x="202" y="202" text-anchor="middle" class="mono-sm">-trimpath -ldflags="-s -w"</text>
  <text x="202" y="224" text-anchor="middle" class="label">Включает ASLR; pclntab ОСТАЁТСЯ</text>
  <rect x="64" y="258" width="276" height="72" class="box"/>
  <text x="202" y="284" text-anchor="middle" class="mono-bold">CGO_ENABLED=0 → netgo</text>
  <text x="202" y="306" text-anchor="middle" class="label">Отключает netcgo (glibc DNS без кэша)</text>
  <text x="202" y="366" text-anchor="middle" class="mono-blue">+ go install dlv (здесь есть Go!)</text>

  <line x1="362" y1="205" x2="415" y2="175" class="line-blue" marker-end="url(#arrowBlue)"/>
  <line x1="362" y1="305" x2="415" y2="335" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="420" y="102" width="578" height="148" rx="6" class="box"/>
  <text x="709" y="132" text-anchor="middle" class="mono-bold">Stage 2: runtime (gcr.io/distroless/static-debian12:nonroot)</text>
  <text x="445" y="164" class="mono-sm">• Содержит /etc/ssl/certs/ca-certificates.crt (в отличие от scratch)</text>
  <text x="445" y="188" class="mono-sm">• USER 65532:65532 (non-root), нет sh/curl/apt → минимальный attack surface</text>
  <text x="445" y="212" class="mono-sm">• Стектрейсы паник полные (имена функций и строки живут в runtime.pclntab)</text>

  <rect x="420" y="268" width="578" height="146" rx="6" class="box-warm"/>
  <text x="709" y="298" text-anchor="middle" class="mono-orange">Stage 3: debug (alpine:3.20 + COPY --from=builder /go/bin/dlv)</text>
  <text x="445" y="330" class="mono-sm">• ОШИБКА: запускать `RUN go install dlv` прямо в Stage alpine (там нет Go!)</text>
  <text x="445" y="354" class="mono-sm">• ПРАВИЛЬНО: скомпилировать dlv в builder и скопировать один бинарник</text>
  <text x="445" y="378" class="mono-sm">• Порт 2345 для headless-отладки на стенде</text>
'''
    },
    # --- МОДУЛЬ 10 ---
    {
        "dir": M10, "filename": "k8s-grpc-l4-vs-l7-cilium.svg",
        "title": "GRPC В KUBERNETES: ЛОВУШКА L4 CLUSTERIP И CILIUM EBPF CNI",
        "subtitle": "Почему HTTP/2 по одному TCP-соединению бьёт в 1 под и как это лечат Headless / L7 Proxy / Cilium (Blind Spots)",
        "caption": "Проблема балансировки gRPC HTTP/2 через L4 ClusterIP и решения через Headless DNS, Gateway API / Envoy и Cilium eBPF",
        "alt": "Схема перекоса нагрузки gRPC через L4 ClusterIP против Headless client-side и L7/eBPF балансировки",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-warm"/>
  <text x="274" y="128" text-anchor="middle" class="mono-orange">L4 ClusterIP (kube-proxy iptables/IPVS)</text>
  <rect x="66" y="156" width="140" height="72" class="box"/><text x="136" y="186" text-anchor="middle" class="mono-bold">gRPC Client</text><text x="136" y="206" text-anchor="middle" class="label">1 HTTP/2 TCP</text>
  <line x1="206" y1="192" x2="290" y2="192" class="line-orange" marker-end="url(#arrowOrange)"/>
  <rect x="295" y="156" width="185" height="58" class="box-warm"/><text x="387" y="182" text-anchor="middle" class="mono-orange">Pod 0: 100% RPS</text><text x="387" y="200" text-anchor="middle" class="label">Все RPC в 1 сокете</text>
  <rect x="295" y="226" width="185" height="52" class="box-dark"/><text x="387" y="256" text-anchor="middle" class="mono-sm">Pod 1: 0% RPS</text>
  <rect x="295" y="290" width="185" height="52" class="box-dark"/><text x="387" y="320" text-anchor="middle" class="mono-sm">Pod 2: 0% RPS</text>
  <text x="274" y="382" text-anchor="middle" class="label">L4 видит лишь момент TCP SYN, но не отдельные RPC-стримы</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box-accent"/>
  <text x="765" y="128" text-anchor="middle" class="mono-blue">Решения: Headless L7 + Cilium eBPF</text>
  <rect x="556" y="152" width="418" height="72" class="box"/>
  <text x="765" y="178" text-anchor="middle" class="mono-blue">1. Headless Service (clusterIP: None)</text>
  <text x="765" y="200" text-anchor="middle" class="label">DNS отдаёт IP всех подов → grpc.NewClient round_robin</text>
  <rect x="556" y="238" width="418" height="72" class="box"/>
  <text x="765" y="264" text-anchor="middle" class="mono-bold">2. L7-прокси (Gateway API / Envoy / Mesh)</text>
  <text x="765" y="286" text-anchor="middle" class="label">Разбирает каждый gRPC-фрейм и распределяет по подам</text>
  <rect x="556" y="324" width="418" height="72" class="box-dark"/>
  <text x="765" y="350" text-anchor="middle" class="mono-blue">3. Cilium eBPF CNI вместо O(N) iptables</text>
  <text x="765" y="372" text-anchor="middle" class="label">BPF Maps + sockops в обход conntrack на узле</text>
'''
    },
    {
        "dir": M10, "filename": "k8s-configmap-dotdotdata-swap.svg",
        "title": "ОБНОВЛЕНИЕ CONFIGMAP В KUBERNETES: СВОП СИМЛИНКА ..DATA",
        "subtitle": "Почему fsnotify на config.json молчит и как ConfigMapReloader отслеживает каталог (step08/runtime.go)",
        "caption": "Механизм atomic_writer Kubelet: атомарное переключение симлинка ..data и корректная подписка fsnotify на родительский каталог",
        "alt": "Схема атомарной подмены каталога ..data в Kubernetes ConfigMap и подписки fsnotify",
        "body": '''
  <rect x="42" y="102" width="465" height="312" rx="6" class="box"/>
  <text x="274" y="132" text-anchor="middle" class="mono-bold">Дерево в /etc/raftkv (Kubelet atomic_writer)</text>
  <rect x="68" y="156" width="412" height="62" class="box-dark"/>
  <text x="86" y="182" class="mono-sm">/etc/raftkv/config.json  ──▶  ..data/config.json</text>
  <text x="86" y="202" class="label">Этот верхний симлинк НЕ меняется никогда!</text>

  <rect x="68" y="234" width="412" height="86" class="box-accent"/>
  <text x="86" y="260" class="mono-blue">..data ──▶ ..data_2026_12_04_v1  (старый inode)</text>
  <text x="86" y="284" class="mono-orange">rename(..data_tmp → ..data) → ..data_v2 (новый!)</text>
  <text x="86" y="306" class="label">Событие inotify приходит именно для имени "..data"</text>

  <text x="274" y="362" text-anchor="middle" class="label">Подписка fsnotify на config.json привязывается</text>
  <text x="274" y="382" text-anchor="middle" class="label">к старому inode и пропускает все обновления!</text>

  <rect x="532" y="102" width="466" height="312" rx="6" class="box-accent"/>
  <text x="765" y="132" text-anchor="middle" class="mono-blue">Паттерн в Go (step08.ConfigMapReloader)</text>
  <rect x="558" y="156" width="414" height="70" class="box"/>
  <text x="765" y="182" text-anchor="middle" class="mono-bold">1. watcher.Add("/etc/raftkv") // родительский каталог</text>
  <text x="765" y="204" text-anchor="middle" class="label">Слушаем события Create / Rename в папке</text>

  <rect x="558" y="242" width="414" height="72" class="box"/>
  <text x="765" y="268" text-anchor="middle" class="mono-bold">2. filepath.Base(ev.Name) == "..data"</text>
  <text x="765" y="290" text-anchor="middle" class="label">Сработал своп Kubelet → вызываем Reload()</text>

  <rect x="558" y="330" width="414" height="66" class="box-dark"/>
  <text x="765" y="356" text-anchor="middle" class="mono-blue">3. current.Store(&amp;cfg) через atomic.Pointer</text>
  <text x="765" y="376" text-anchor="middle" class="label">Мгновенное lock-free обновление без рестарта пода</text>
'''
    },
    {
        "dir": M10, "filename": "k8s-gateway-api-canary-routing.svg",
        "title": "KUBERNETES GATEWAY API И CANARY-ДЕПЛОЙ С APP_BUILD_INFO",
        "subtitle": "Эволюция от Ingress с вендорными аннотациями к HTTPRoute и мониторингу версий без взрыва гистограмм",
        "caption": "Ролевая модель Gateway API (GatewayClass → Gateway → HTTPRoute) и корректный PromQL Canary через app_build_info + group_left",
        "alt": "Схема роутинга Kubernetes Gateway API 90/10 Canary и метрики app_build_info",
        "body": '''
  <rect x="42" y="98" width="465" height="320" rx="6" class="box-accent"/>
  <text x="274" y="128" text-anchor="middle" class="mono-blue">Gateway API (gateway-httproute.yaml)</text>
  <rect x="68" y="152" width="412" height="58" class="box-dark"/>
  <text x="274" y="176" text-anchor="middle" class="mono-bold">GatewayClass ("cilium") — Провайдер инфры</text>
  <text x="274" y="196" text-anchor="middle" class="label">Выбирает eBPF / Envoy контроллер кластера</text>
  <rect x="68" y="224" width="412" height="58" class="box"/>
  <text x="274" y="248" text-anchor="middle" class="mono-bold">Gateway ("raftkv-gateway":443) — Платформа</text>
  <text x="274" y="268" text-anchor="middle" class="label">Управляет TLS-слушателями и сертификатами</text>
  <rect x="68" y="296" width="412" height="100" class="box-warm"/>
  <text x="274" y="324" text-anchor="middle" class="mono-orange">HTTPRoute ("/kv") — Команда сервиса</text>
  <text x="274" y="346" text-anchor="middle" class="mono-sm">raftkv-headless: 90%  |  raftkv-canary: 10%</text>
  <text x="274" y="368" text-anchor="middle" class="label">Кросс-неймспейс через ReferenceGrant, 0 аннотаций</text>

  <rect x="532" y="98" width="466" height="320" rx="6" class="box"/>
  <text x="765" y="128" text-anchor="middle" class="mono-bold">Canary-метрики: app_build_info (M19.18)</text>
  <rect x="558" y="152" width="414" height="92" class="box-warm"/>
  <text x="765" y="178" text-anchor="middle" class="mono-orange">ЗАПРЕЩЕНО: метка version в HistogramVec!</text>
  <text x="765" y="200" text-anchor="middle" class="label">Каждый Canary-релиз дробит историю бакетов</text>
  <text x="765" y="220" text-anchor="middle" class="label">и умножает число рядов в TSDB</text>

  <rect x="558" y="260" width="414" height="136" class="box-accent"/>
  <text x="765" y="286" text-anchor="middle" class="mono-blue">ПРАВИЛЬНО: Info-метрика + group_left</text>
  <text x="765" y="312" text-anchor="middle" class="mono-sm">app_build_info&#123;pod="...", version="v1.1"&#125; 1</text>
  <text x="765" y="338" text-anchor="middle" class="mono-sm">rate(http_requests_total[5m])</text>
  <text x="765" y="358" text-anchor="middle" class="mono-sm">* on(pod) group_left(version) app_build_info</text>
  <text x="765" y="380" text-anchor="middle" class="label">Чистый срез по версиям без раздувания гистограмм</text>
'''
    },
    {
        "dir": M10, "filename": "raftkv-final-k8s-topology.svg",
        "title": "ФИНАЛЬНАЯ ТОПОЛОГИЯ RAFTKV В KUBERNETES (V1.0.0)",
        "subtitle": "Сквозная интеграция: Gateway API + Cilium NetworkPolicy + StatefulSet (OrderedReady) + PDB + mTLS + OTel",
        "caption": "Финальная схема кластера RaftKV (project/final/ + project/deploy/k8s/): периметр, кворум из 3 подов и контур наблюдаемости",
        "alt": "Итоговая архитектура продакшен-кластера RaftKV в Kubernetes",
        "body": '''
  <rect x="42" y="102" width="215" height="312" rx="6" class="box-accent"/>
  <text x="149" y="132" text-anchor="middle" class="mono-blue">Входной контур</text>
  <rect x="62" y="156" width="175" height="68" class="box"/>
  <text x="149" y="184" text-anchor="middle" class="mono-bold">Gateway API</text>
  <text x="149" y="204" text-anchor="middle" class="label">TLS 1.3 + Canary</text>
  <rect x="62" y="242" width="175" height="68" class="box-warm"/>
  <text x="149" y="270" text-anchor="middle" class="mono-orange">NetworkPolicy</text>
  <text x="149" y="290" text-anchor="middle" class="label">Default Deny + 53</text>
  <rect x="62" y="326" width="175" height="68" class="box-dark"/>
  <text x="149" y="354" text-anchor="middle" class="mono-bold">AppSec Layer</text>
  <text x="149" y="374" text-anchor="middle" class="label">CORS, Anti-Replay</text>

  <line x1="257" y1="256" x2="296" y2="256" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="301" y="102" width="420" height="312" rx="6" class="box"/>
  <text x="511" y="132" text-anchor="middle" class="mono-bold">StatefulSet raftkv (PDB minAvailable: 2)</text>
  <rect x="325" y="154" width="372" height="58" class="box-accent"/>
  <text x="511" y="180" text-anchor="middle" class="mono-blue">raftkv-0 (Leader) · mTLS SPIFFE + Ed25519 JWT</text>
  <text x="511" y="198" text-anchor="middle" class="label">PVC 10Gi · GOMEMLIMIT=420MiB · ReadOnlyRootFS</text>

  <rect x="325" y="226" width="372" height="58" class="box-dark"/>
  <text x="511" y="252" text-anchor="middle" class="mono-bold">raftkv-1 (Follower) · Pre-Vote + Snapshots</text>
  <text x="511" y="270" text-anchor="middle" class="label">OrderedReady ждёт /readyz предыдущего пода</text>

  <rect x="325" y="298" width="372" height="58" class="box-dark"/>
  <text x="511" y="324" text-anchor="middle" class="mono-bold">raftkv-2 (Follower) · Headless DNS</text>
  <text x="511" y="342" text-anchor="middle" class="label">publishNotReadyAddresses: true</text>

  <text x="511" y="388" text-anchor="middle" class="mono-sm">distroless:nonroot (65532) + PIE + os.OpenRoot</text>

  <line x1="721" y1="256" x2="760" y2="256" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="765" y="102" width="233" height="312" rx="6" class="box-warm"/>
  <text x="881" y="132" text-anchor="middle" class="mono-orange">Observability</text>
  <rect x="785" y="156" width="193" height="72" class="box"/>
  <text x="881" y="184" text-anchor="middle" class="mono-bold">Prometheus /metrics</text>
  <text x="881" y="206" text-anchor="middle" class="label">r.Pattern + Burn 14.4</text>
  <rect x="785" y="242" width="193" height="72" class="box"/>
  <text x="881" y="270" text-anchor="middle" class="mono-bold">OTel Tempo / Jaeger</text>
  <text x="881" y="292" text-anchor="middle" class="label">traceparent + Error</text>
  <rect x="785" y="328" width="193" height="68" class="box"/>
  <text x="881" y="356" text-anchor="middle" class="mono-bold">Async slog + Drain</text>
  <text x="881" y="376" text-anchor="middle" class="label">RedactAttr + Shutdown</text>
'''
    },
]


def main() -> int:
    for item in DIAGRAMS:
        media_dir = os.path.join(ROOT, item["dir"], "media")
        os.makedirs(media_dir, exist_ok=True)
        svg_path = os.path.join(media_dir, item["filename"])
        svg_text = wrap_svg(1040, 460, item["title"], item["subtitle"], item["body"])
        ET.fromstring(svg_text)
        with open(svg_path, "w", encoding="utf-8", newline="\n") as fp:
            fp.write(svg_text)

        credits_path = os.path.join(media_dir, "credits.toml")
        entry = {
            "caption": item["caption"],
            "alt": item["alt"],
            "author": "go-textbook-v2 (собственная схема, стиль инженерного чертежа)",
            "license": "own",
            "source": "book/tools/generate_diagrams.py",
            "invert_dark": True,
        }
        block = credits_block(item["filename"], entry, ["Техническая схема урока"])
        write_credits(credits_path, item["filename"], block)
        load_credits(credits_path)
        size_kb = os.path.getsize(svg_path) / 1024.0
        print(f"OK {item['filename']} ({size_kb:.1f} KB)")
    print(f"\nGenerated {len(DIAGRAMS)} diagrams successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
