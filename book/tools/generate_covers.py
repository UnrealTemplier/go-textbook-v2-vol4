#!/usr/bin/env python3
"""
book/tools/generate_covers.py
Генерация 10 обложек разделов Тома 4 в едином стиле инженерного чертежа
(Bell Labs Technical Journal / Blueprint, 1200×675, светлый фон #fcfaf5 + тёмные линии + акценты #0369a1 и #c2410c,
invert_dark = true, license = "own") и обновление соответствующих media/credits.toml.
"""

import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from book.tools.commons_fetch import credits_block, write_credits  # noqa: E402
from engine.media import load_credits  # noqa: E402

HEADER = '''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675">
  <defs>
    <pattern id="minorGrid" width="25" height="25" patternUnits="userSpaceOnUse">
      <path d="M 25 0 L 0 0 0 25" fill="none" stroke="#e2e8f0" stroke-width="0.8"/>
    </pattern>
    <pattern id="majorGrid" width="125" height="125" patternUnits="userSpaceOnUse">
      <rect width="125" height="125" fill="url(#minorGrid)"/>
      <path d="M 125 0 L 0 0 0 125" fill="none" stroke="#cbd5e1" stroke-width="1.4"/>
    </pattern>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#1e293b"/>
    </marker>
    <marker id="arrowBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0369a1"/>
    </marker>
    <marker id="arrowOrange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#c2410c"/>
    </marker>
  </defs>
  <style>
    .bg { fill: #fcfaf5; }
    .frame { fill: none; stroke: #1e293b; stroke-width: 2.5; }
    .inner-frame { fill: none; stroke: #475569; stroke-width: 1; }
    .box { fill: #ffffff; stroke: #1e293b; stroke-width: 2; }
    .box-accent { fill: #f0f9ff; stroke: #0369a1; stroke-width: 2.2; }
    .box-warm { fill: #fff7ed; stroke: #c2410c; stroke-width: 2.2; }
    .box-dark { fill: #f1f5f9; stroke: #334155; stroke-width: 2; }
    .line { fill: none; stroke: #1e293b; stroke-width: 2.2; }
    .line-blue { fill: none; stroke: #0369a1; stroke-width: 2.4; }
    .line-orange { fill: none; stroke: #c2410c; stroke-width: 2.4; }
    .line-dash { fill: none; stroke: #64748b; stroke-width: 1.6; stroke-dasharray: 6 4; }
    .title { font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 22px; font-weight: 700; fill: #0f172a; }
    .sub { font-family: "Inter", "IBM Plex Sans", sans-serif; font-size: 14.5px; fill: #334155; }
    .mono { font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 14px; fill: #0f172a; }
    .mono-bold { font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 15px; font-weight: 700; fill: #0f172a; }
    .mono-blue { font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 14px; font-weight: 700; fill: #0369a1; }
    .mono-orange { font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 14px; font-weight: 700; fill: #c2410c; }
    .label { font-family: "Inter", "IBM Plex Sans", sans-serif; font-size: 13px; fill: #475569; }
    .stamp { font-family: "JetBrains Mono", "Fira Code", monospace; font-size: 11px; fill: #475569; letter-spacing: 0.5px; }
  </style>
  <rect width="1200" height="675" class="bg"/>
  <rect x="25" y="25" width="1150" height="625" fill="url(#majorGrid)"/>
  <rect x="25" y="25" width="1150" height="625" class="frame"/>
  <rect x="31" y="31" width="1138" height="613" class="inner-frame"/>
'''


def footer_block(code: str, title: str, subtitle: str) -> str:
    return f'''
  <rect x="31" y="31" width="1138" height="68" fill="#f8fafc" stroke="#1e293b" stroke-width="1.5"/>
  <rect x="31" y="31" width="135" height="68" fill="#0369a1"/>
  <text x="98" y="72" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="22" font-weight="700" fill="#ffffff">{code}</text>
  <text x="188" y="61" class="title">{title}</text>
  <text x="188" y="84" class="sub">{subtitle}</text>

  <rect x="775" y="592" width="394" height="52" fill="#f8fafc" stroke="#1e293b" stroke-width="1.5"/>
  <line x1="910" y1="592" x2="910" y2="644" stroke="#475569" stroke-width="1"/>
  <line x1="1060" y1="592" x2="1060" y2="644" stroke="#475569" stroke-width="1"/>
  <text x="842" y="613" text-anchor="middle" class="stamp">GO-TEXTBOOK-V2</text>
  <text x="842" y="632" text-anchor="middle" class="mono-blue">VOL.4 · GO 1.24</text>
  <text x="985" y="613" text-anchor="middle" class="stamp">ЛИСТ / ЧЕРТЁЖ</text>
  <text x="985" y="632" text-anchor="middle" class="mono">{code}</text>
  <text x="1114" y="613" text-anchor="middle" class="stamp">МАСШТАБ</text>
  <text x="1114" y="632" text-anchor="middle" class="mono">1:1</text>
</svg>
'''


COVERS = [
    {
        "dir": "sources/1. Природа распределённых систем, время и CAP_PACELC",
        "filename": "cover-module-01-distributed-time-cap.svg",
        "code": "MOD 01",
        "title": "РАСПРЕДЕЛЁННЫЕ СИСТЕМЫ, ВРЕМЯ И CAP/PACELC",
        "subtitle": "10 глав: Partial Failure, Tail Latency, NTP/PTP, монотонное время, HLC, CAP, PACELC и NetSim",
        "caption": "Инженерная карта Модуля 1: частичные отказы, дрейф часов, гибридное время HLC и компромисс CAP/PACELC (project/step01/)",
        "alt": "Инженерный чертёж Модуля 1: симулятор сети NetSim, гибридные логические часы HLC и модель CAP/PACELC",
        "body": '''
  <rect x="65" y="135" width="335" height="235" rx="6" class="box-accent"/>
  <text x="232" y="166" text-anchor="middle" class="mono-blue">1. СЕТЬ И PARTIAL FAILURE</text>
  <rect x="90" y="188" width="285" height="68" class="box"/>
  <text x="232" y="214" text-anchor="middle" class="mono-bold">NetSim (seed, DropProb, Delay)</text>
  <text x="232" y="236" text-anchor="middle" class="label">Асимметричные разрывы и потери</text>
  <rect x="90" y="276" width="285" height="72" class="box-warm"/>
  <text x="232" y="302" text-anchor="middle" class="mono-orange">Tail Latency: 1 - 0.99^N</text>
  <text x="232" y="324" text-anchor="middle" class="label">Веерные запросы и Hedged Requests</text>

  <line x1="400" y1="252" x2="436" y2="252" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="440" y="135" width="320" height="235" rx="6" class="box"/>
  <text x="600" y="166" text-anchor="middle" class="mono-bold">2. ВРЕМЯ И ПРИЧИННОСТЬ</text>
  <rect x="465" y="188" width="270" height="68" class="box-dark"/>
  <text x="600" y="214" text-anchor="middle" class="mono-bold">NTP Drift vs Monotonic</text>
  <text x="600" y="236" text-anchor="middle" class="label">wall vs ext в time.Time (Go)</text>
  <rect x="465" y="276" width="270" height="72" class="box-accent"/>
  <text x="600" y="302" text-anchor="middle" class="mono-blue">Hybrid Logical Clock (HLC)</text>
  <text x="600" y="324" text-anchor="middle" class="label">WallMS + Logical + NodeID</text>

  <line x1="760" y1="252" x2="796" y2="252" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="800" y="135" width="340" height="235" rx="6" class="box-warm"/>
  <text x="970" y="166" text-anchor="middle" class="mono-orange">3. CAP И PACELC</text>
  <rect x="825" y="188" width="290" height="68" class="box"/>
  <text x="970" y="214" text-anchor="middle" class="mono-bold">При разрыве (P): CP vs AP</text>
  <text x="970" y="236" text-anchor="middle" class="label">Отказ в меньшинстве или ветвление</text>
  <rect x="825" y="276" width="290" height="72" class="box"/>
  <text x="970" y="302" text-anchor="middle" class="mono-bold">В норме (E): Latency vs Consistency</text>
  <text x="970" y="324" text-anchor="middle" class="label">RaftKV = PC/EC (кворум всегда)</text>

  <rect x="65" y="398" width="1075" height="162" rx="6" class="box"/>
  <text x="600" y="430" text-anchor="middle" class="mono-bold">ФУНДАМЕНТ RAFTKV (STEP 01): ЧТО ПРОИСХОДИТ МЕЖДУ УЗЛАМИ</text>
  <rect x="95" y="456" width="295" height="78" class="box-dark"/>
  <text x="242" y="486" text-anchor="middle" class="mono-bold">Node A (ts=1000.0)</text>
  <text x="242" y="510" text-anchor="middle" class="label">Локальное событие и Partition</text>
  <line x1="390" y1="495" x2="465" y2="495" class="line-orange" marker-end="url(#arrowOrange)"/>
  <rect x="470" y="456" width="260" height="78" class="box-accent"/>
  <text x="600" y="486" text-anchor="middle" class="mono-blue">NetSim Channel</text>
  <text x="600" y="510" text-anchor="middle" class="label">Задержка, дроп, разрыв</text>
  <line x1="730" y1="495" x2="805" y2="495" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="810" y="456" width="295" height="78" class="box-dark"/>
  <text x="957" y="486" text-anchor="middle" class="mono-bold">Node B (HLC Update)</text>
  <text x="957" y="510" text-anchor="middle" class="label">max(pt, local, remote) + 1</text>
'''
    },
    {
        "dir": "sources/2. Консенсус — Raft, Paxos, кворумные блокировки и выбор лидера",
        "filename": "cover-module-02-consensus-raft.svg",
        "code": "MOD 02",
        "title": "КОНСЕНСУС: RAFT, PRE-VOTE, СНАПШОТЫ И БЛОКИРОВКИ",
        "subtitle": "11 глав: теорема FLP, выборы с Pre-Vote, AppendEntries, Figure 8, ReadIndex, Log Compaction, Paxos и Redis Lua",
        "caption": "Инженерная карта Модуля 2: конечный автомат Raft с Pre-Vote, компактизацией журнала и fencing tokens (project/step02/)",
        "alt": "Инженерный чертёж Модуля 2: состояния узла Raft, Pre-Vote, репликация журнала, ReadIndex и снапшоты",
        "body": '''
  <rect x="60" y="135" width="350" height="235" rx="6" class="box-accent"/>
  <text x="235" y="166" text-anchor="middle" class="mono-blue">1. ВЫБОРЫ И PRE-VOTE</text>
  <rect x="85" y="188" width="135" height="72" class="box"/>
  <text x="152" y="216" text-anchor="middle" class="mono-bold">Follower</text>
  <text x="152" y="238" text-anchor="middle" class="label">Election Timer</text>
  <line x1="220" y1="224" x2="246" y2="224" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="250" y="188" width="135" height="72" class="box-warm"/>
  <text x="317" y="216" text-anchor="middle" class="mono-orange">Pre-Vote</text>
  <text x="317" y="238" text-anchor="middle" class="label">Терм не растёт</text>
  <rect x="85" y="278" width="300" height="70" class="box-dark"/>
  <text x="235" y="305" text-anchor="middle" class="mono-bold">Candidate → Leader (Quorum)</text>
  <text x="235" y="327" text-anchor="middle" class="label">RequestVote + isLogUpToDate</text>

  <rect x="440" y="135" width="350" height="235" rx="6" class="box"/>
  <text x="615" y="166" text-anchor="middle" class="mono-bold">2. ЖУРНАЛ И СНАПШОТЫ</text>
  <rect x="465" y="188" width="300" height="72" class="box-accent"/>
  <text x="615" y="214" text-anchor="middle" class="mono-blue">AppendEntries &amp; Figure 8</text>
  <text x="615" y="236" text-anchor="middle" class="label">ConflictTerm/Index + currentTerm</text>
  <rect x="465" y="278" width="300" height="70" class="box-warm"/>
  <text x="615" y="305" text-anchor="middle" class="mono-orange">CompactSnapshot + InstallSnapshot</text>
  <text x="615" y="327" text-anchor="middle" class="label">Отсечение WAL без переполнения</text>

  <rect x="820" y="135" width="320" height="235" rx="6" class="box-dark"/>
  <text x="980" y="166" text-anchor="middle" class="mono-bold">3. ЧТЕНИЯ И БЛОКИРОВКИ</text>
  <rect x="845" y="188" width="270" height="72" class="box"/>
  <text x="980" y="214" text-anchor="middle" class="mono-blue">Linearizable ReadIndex</text>
  <text x="980" y="236" text-anchor="middle" class="label">Heartbeat-кворум без записи в лог</text>
  <rect x="845" y="278" width="270" height="70" class="box"/>
  <text x="980" y="305" text-anchor="middle" class="mono-orange">Redis SET NX + Lua + Fencing</text>
  <text x="980" y="327" text-anchor="middle" class="label">Защита от зомби-процессов</text>

  <rect x="60" y="398" width="1080" height="162" rx="6" class="box"/>
  <text x="600" y="428" text-anchor="middle" class="mono-bold">АРХИТЕКТУРА РЕПЛИЦИРУЕМОГО АВТОМАТА СОСТОЯНИЙ (RSM STEP 02)</text>
  <rect x="90" y="454" width="210" height="80" class="box-accent"/>
  <text x="195" y="484" text-anchor="middle" class="mono-blue">Client Propose</text>
  <text x="195" y="506" text-anchor="middle" class="label">SET / DEL на Лидера</text>
  <line x1="300" y1="494" x2="345" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="350" y="454" width="230" height="80" class="box-dark"/>
  <text x="465" y="484" text-anchor="middle" class="mono-bold">WAL + Quorum</text>
  <text x="465" y="506" text-anchor="middle" class="label">commitIndex растёт</text>
  <line x1="580" y1="494" x2="625" y2="494" class="line-orange" marker-end="url(#arrowOrange)"/>
  <rect x="630" y="454" width="230" height="80" class="box-warm"/>
  <text x="745" y="484" text-anchor="middle" class="mono-orange">Deterministic Apply</text>
  <text x="745" y="506" text-anchor="middle" class="label">0 time.Now(), 0 rand</text>
  <line x1="860" y1="494" x2="905" y2="494" class="line" marker-end="url(#arrow)"/>
  <rect x="910" y="454" width="200" height="80" class="box"/>
  <text x="1010" y="484" text-anchor="middle" class="mono-bold">KV State + Snap</text>
  <text x="1010" y="506" text-anchor="middle" class="label">lastApplied → ответам</text>
'''
    },
    {
        "dir": "sources/3. Модели согласованности, кворумы, Vector Clocks и CRDT",
        "filename": "cover-module-03-consistency-quorums-crdt.svg",
        "code": "MOD 03",
        "title": "СОГЛАСОВАННОСТЬ, КВОРУМЫ N/W/R, VECTOR CLOCKS И CRDT",
        "subtitle": "11 глав: Linearizability, RYW с uint64 LSN, Read Repair, VectorClock без copylocks, G-Counter, 2PC и границы сервисов",
        "caption": "Инженерная карта Модуля 3: спектр согласованности, кворумная репликация, причинность и бесконфликтные типы CRDT (project/step03/)",
        "alt": "Инженерный чертёж Модуля 3: Read-Your-Writes с uint64 LSN, кворум N/W/R, Read Repair и слияние CRDT без дедлоков",
        "body": '''
  <rect x="60" y="135" width="335" height="235" rx="6" class="box-accent"/>
  <text x="227" y="166" text-anchor="middle" class="mono-blue">1. МОДЕЛИ И КВОРУМЫ</text>
  <rect x="85" y="188" width="285" height="72" class="box"/>
  <text x="227" y="214" text-anchor="middle" class="mono-bold">R + W &gt; N (len(replicas) + 1)</text>
  <text x="227" y="236" text-anchor="middle" class="label">2-узловой кворум = 2, фон на N-W</text>
  <rect x="85" y="278" width="285" height="70" class="box-dark"/>
  <text x="227" y="305" text-anchor="middle" class="mono-bold">Read-Your-Writes (uint64 LSN)</text>
  <text x="227" y="327" text-anchor="middle" class="label">Никакого строкового "100" &lt; "20"</text>

  <rect x="430" y="135" width="340" height="235" rx="6" class="box"/>
  <text x="600" y="166" text-anchor="middle" class="mono-bold">2. РЕМОНТ И ПРИЧИННОСТЬ</text>
  <rect x="455" y="188" width="290" height="72" class="box-warm"/>
  <text x="600" y="214" text-anchor="middle" class="mono-orange">Двухпроходный Read Repair</text>
  <text x="600" y="236" text-anchor="middle" class="label">Чиним все отставшие, включая равных</text>
  <rect x="455" y="278" width="290" height="70" class="box-accent"/>
  <text x="600" y="305" text-anchor="middle" class="mono-blue">*VectorClock (no copylocks)</text>
  <text x="600" y="327" text-anchor="middle" class="label">Before / After / Concurrent (Siblings)</text>

  <rect x="805" y="135" width="335" height="235" rx="6" class="box-warm"/>
  <text x="972" y="166" text-anchor="middle" class="mono-orange">3. CRDT И ГРАНИЦЫ</text>
  <rect x="830" y="188" width="285" height="72" class="box"/>
  <text x="972" y="214" text-anchor="middle" class="mono-bold">GCounter / PNCounter / OR-Set</text>
  <text x="972" y="236" text-anchor="middle" class="label">Merge через StateCopy() без AB-BA</text>
  <rect x="830" y="278" width="285" height="70" class="box-dark"/>
  <text x="972" y="305" text-anchor="middle" class="mono-bold">2PC vs Мост к Сагам Тома 3</text>
  <text x="972" y="327" text-anchor="middle" class="label">Database per Service без монолита</text>

  <rect x="60" y="398" width="1080" height="162" rx="6" class="box"/>
  <text x="600" y="428" text-anchor="middle" class="mono-bold">ПОЛУРЕШЁТКА СЛИЯНИЯ (LUB) И КВОРУМНОЕ ЧТЕНИЕ В STEP 03</text>
  <rect x="100" y="454" width="290" height="80" class="box-dark"/>
  <text x="245" y="484" text-anchor="middle" class="mono-bold">Replica 1 (ts=10)</text>
  <text x="245" y="508" text-anchor="middle" class="label">Равная устаревшая метка</text>
  <rect x="455" y="454" width="290" height="80" class="box-dark"/>
  <text x="600" y="484" text-anchor="middle" class="mono-bold">Replica 2 (ts=10)</text>
  <text x="600" y="508" text-anchor="middle" class="label">Также требует ремонта</text>
  <rect x="810" y="454" width="290" height="80" class="box-accent"/>
  <text x="955" y="484" text-anchor="middle" class="mono-blue">Replica 3 (ts=20)</text>
  <text x="955" y="508" text-anchor="middle" class="label">Побеждает и лечит обеих</text>
'''
    },
    {
        "dir": "sources/4. Отказоустойчивость, Chaos Engineering и динамика распределённых сервисов",
        "filename": "cover-module-04-resilience-chaos.svg",
        "code": "MOD 04",
        "title": "ОТКАЗОУСТОЙЧИВОСТЬ, SINGLEFLIGHT И CHAOS ENGINEERING",
        "subtitle": "13 глав: DNS/Keep-Alive, atomic.Pointer[T], Retry + Full Jitter, Circuit Breaker, Bulkhead, Load Shedding и Chaos",
        "caption": "Инженерная карта Модуля 4: эшелонированная защита от каскадных отказов и инъекция сбоев (project/step04/)",
        "alt": "Инженерный чертёж Модуля 4: Circuit Breaker, Retry с Full Jitter, Singleflight, Bulkhead, Load Shedding и ChaosTransport",
        "body": '''
  <rect x="60" y="135" width="1080" height="215" rx="6" class="box"/>
  <text x="600" y="166" text-anchor="middle" class="mono-bold">ЛИНИЯ ОБОРОНЫ РАСПРЕДЕЛЁННОГО ВЫЗОВА (STEP 04)</text>

  <rect x="85" y="192" width="175" height="125" rx="4" class="box-dark"/>
  <text x="172" y="222" text-anchor="middle" class="mono-bold">Load Shedder</text>
  <text x="172" y="246" text-anchor="middle" class="label">Сброс перегрузки</text>
  <text x="172" y="266" text-anchor="middle" class="label">TokenBucket по</text>
  <text x="172" y="286" text-anchor="middle" class="mono-sm">SplitHostPort</text>

  <line x1="260" y1="254" x2="290" y2="254" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="294" y="192" width="175" height="125" rx="4" class="box-accent"/>
  <text x="381" y="222" text-anchor="middle" class="mono-blue">Singleflight[T]</text>
  <text x="381" y="246" text-anchor="middle" class="label">1 запрос вместо</text>
  <text x="381" y="266" text-anchor="middle" class="label">1000 в кэш</text>
  <text x="381" y="286" text-anchor="middle" class="mono-sm">Thundering Herd</text>

  <line x1="469" y1="254" x2="499" y2="254" class="line-blue" marker-end="url(#arrowBlue)"/>

  <rect x="503" y="192" width="180" height="125" rx="4" class="box-dark"/>
  <text x="593" y="222" text-anchor="middle" class="mono-bold">Bulkhead</text>
  <text x="593" y="246" text-anchor="middle" class="label">Изоляция отсеков</text>
  <text x="593" y="266" text-anchor="middle" class="label">и error-канал</text>
  <text x="593" y="286" text-anchor="middle" class="mono-sm">без 100мс маски</text>

  <line x1="683" y1="254" x2="713" y2="254" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="717" y="192" width="195" height="125" rx="4" class="box-warm"/>
  <text x="814" y="222" text-anchor="middle" class="mono-orange">Circuit Breaker</text>
  <text x="814" y="246" text-anchor="middle" class="label">Closed / Open /</text>
  <text x="814" y="266" text-anchor="middle" class="label">Half-Open пробы</text>
  <text x="814" y="286" text-anchor="middle" class="mono-sm">ErrTooManyReq</text>

  <line x1="912" y1="254" x2="942" y2="254" class="line-orange" marker-end="url(#arrowOrange)"/>

  <rect x="946" y="192" width="170" height="125" rx="4" class="box"/>
  <text x="1031" y="222" text-anchor="middle" class="mono-bold">Retry Jitter</text>
  <text x="1031" y="246" text-anchor="middle" class="label">Full Jitter +</text>
  <text x="1031" y="266" text-anchor="middle" class="label">IsTransient без</text>
  <text x="1031" y="286" text-anchor="middle" class="mono-sm">Temporary()</text>

  <rect x="60" y="378" width="525" height="182" rx="6" class="box-accent"/>
  <text x="322" y="410" text-anchor="middle" class="mono-blue">ДИНАМИКА СЕРВИСОВ БЕЗ МИФОВ</text>
  <text x="88" y="444" class="mono-bold">• Service Discovery &amp; DNS:</text>
  <text x="88" y="468" class="label">net.Resolver не кэширует DNS; трафик залипает из-за Keep-Alive</text>
  <text x="88" y="498" class="mono-bold">• HotConfig с atomic.Pointer[T]:</text>
  <text x="88" y="522" class="label">Lock-free чтение снимков без гонок и ручных кастов atomic.Value</text>

  <rect x="615" y="378" width="525" height="182" rx="6" class="box-warm"/>
  <text x="877" y="410" text-anchor="middle" class="mono-orange">CHAOS ENGINEERING &amp; HEALTH</text>
  <text x="643" y="444" class="mono-bold">• Health Probes без каскада:</text>
  <text x="643" y="468" class="label">/readyz проверяет готовность процесса, а не валит 100 подов от БД</text>
  <text x="643" y="498" class="mono-bold">• ChaosTransport &amp; Game Days:</text>
  <text x="643" y="522" class="label">Инъекция задержек, 503 и разрывов до прихода реального сбоя</text>
'''
    },
    {
        "dir": "sources/5. Криптография Go, TLS_1_3, mTLS, аутентификация и авторизация",
        "filename": "cover-module-05-crypto-mtls-auth.svg",
        "code": "MOD 05",
        "title": "КРИПТОГРАФИЯ GO, TLS 1.3, MTLS И АВТОРИЗАЦИЯ",
        "subtitle": "13 глав: STRIDE, AEAD, bigmod/ecdh, TLS 1.3 + Rapid Reset, SPIFFE mTLS, Argon2id PHC, JWT EdDSA, OAuth 2.0 и RBAC",
        "caption": "Инженерная карта Модуля 5: прикладная криптография Go 1.24, взаимный TLS по SPIFFE SAN и OAuth 2.0 / RBAC (project/step05/)",
        "alt": "Инженерный чертёж Модуля 5: TLS 1.3, mTLS со SPIFFE URI SAN, crypto/ecdh, Argon2id PHC, Ed25519 JWT и RBAC/ABAC",
        "body": '''
  <rect x="60" y="135" width="340" height="235" rx="6" class="box-accent"/>
  <text x="230" y="166" text-anchor="middle" class="mono-blue">1. КРИПТОПРИМИТИВЫ GO 1.24</text>
  <rect x="85" y="188" width="290" height="72" class="box"/>
  <text x="230" y="214" text-anchor="middle" class="mono-bold">AES-GCM · ChaCha20 · X25519</text>
  <text x="230" y="236" text-anchor="middle" class="label">bigmod/nistec без аллокаций, ecdh</text>
  <rect x="85" y="278" width="290" height="70" class="box-dark"/>
  <text x="230" y="305" text-anchor="middle" class="mono-bold">crypto/rand.Text() + ConstantTime</text>
  <text x="230" y="327" text-anchor="middle" class="label">Запрет RSA &lt; 1024 (rsa1024min)</text>

  <rect x="430" y="135" width="340" height="235" rx="6" class="box-warm"/>
  <text x="600" y="166" text-anchor="middle" class="mono-orange">2. TLS 1.3 И MTLS SPIFFE</text>
  <rect x="455" y="188" width="290" height="72" class="box"/>
  <text x="600" y="214" text-anchor="middle" class="mono-bold">1-RTT Handshake + PFS</text>
  <text x="600" y="236" text-anchor="middle" class="label">Защита от HTTP/2 Rapid Reset</text>
  <rect x="455" y="278" width="290" height="70" class="box"/>
  <text x="600" y="305" text-anchor="middle" class="mono-orange">X.509 URI SAN (не CommonName)</text>
  <text x="600" y="327" text-anchor="middle" class="label">spiffe://raftkv.local/ns/prod/sa/...</text>

  <rect x="800" y="135" width="340" height="235" rx="6" class="box"/>
  <text x="970" y="166" text-anchor="middle" class="mono-blue">3. АУТЕНТИФИКАЦИЯ И RBAC</text>
  <rect x="825" y="188" width="290" height="72" class="box-dark"/>
  <text x="970" y="214" text-anchor="middle" class="mono-bold">Argon2id PHC + EdDSA JWT</text>
  <text x="970" y="236" text-anchor="middle" class="label">RegisteredClaims.Subject без дубля</text>
  <rect x="825" y="278" width="290" height="70" class="box-accent"/>
  <text x="970" y="305" text-anchor="middle" class="mono-blue">OAuth 2.0 PKCE + Redis Lua</text>
  <text x="970" y="327" text-anchor="middle" class="label">Ротация токенов + RBAC/ABAC тенанта</text>

  <rect x="60" y="398" width="1080" height="162" rx="6" class="box"/>
  <text x="600" y="428" text-anchor="middle" class="mono-bold">ТРИ РУБЕЖА ЗАЩИТЫ ЗАПРОСА В RAFTKV (STEP 05)</text>
  <rect x="95" y="454" width="300" height="80" class="box-warm"/>
  <text x="245" y="484" text-anchor="middle" class="mono-orange">1. Канал: TLS 1.3 + mTLS</text>
  <text x="245" y="508" text-anchor="middle" class="label">Проверка SPIFFE SAN до HTTP</text>
  <line x1="395" y1="494" x2="445" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="450" y="454" width="300" height="80" class="box-accent"/>
  <text x="600" y="484" text-anchor="middle" class="mono-blue">2. Личность: Ed25519 JWT</text>
  <text x="600" y="508" text-anchor="middle" class="label">Подпись alg, exp, sub, aud</text>
  <line x1="750" y1="494" x2="800" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="805" y="454" width="300" height="80" class="box-dark"/>
  <text x="955" y="484" text-anchor="middle" class="mono-bold">3. Права: RBAC + Tenant ABAC</text>
  <text x="955" y="508" text-anchor="middle" class="label">Изоляция ключей acme:* от beta:*</text>
'''
    },
    {
        "dir": "sources/6. AppSec — уязвимости, защита API, секреты и Supply Chain",
        "filename": "cover-module-06-appsec-perimeter.svg",
        "code": "MOD 06",
        "title": "APPSEC: УЯЗВИМОСТИ, ЗАЩИТА API, СЕКРЕТЫ И SUPPLY CHAIN",
        "subtitle": "13 глав: SQL/Cmd Injection, CSRF, SSRF, os.OpenRoot, TOCTOU, CORS Vary, Anti-Replay, Vault и govulncheck",
        "caption": "Инженерная карта Модуля 6: защитный периметр Go-сервиса от инъекций, SSRF, обхода путей и утечек секретов (project/step06/)",
        "alt": "Инженерный чертёж Модуля 6: SSRF DialContext, Go 1.24 os.OpenRoot, Anti-Replay HMAC до nonce, SecretString и Vault",
        "body": '''
  <rect x="60" y="135" width="340" height="235" rx="6" class="box-warm"/>
  <text x="230" y="166" text-anchor="middle" class="mono-orange">1. УЯЗВИМОСТИ КОДА И ФС</text>
  <rect x="85" y="188" width="290" height="72" class="box"/>
  <text x="230" y="214" text-anchor="middle" class="mono-bold">os.OpenRoot (Go 1.24)</text>
  <text x="230" y="236" text-anchor="middle" class="label">Блокирует симлинки на уровне ОС</text>
  <rect x="85" y="278" width="290" height="70" class="box"/>
  <text x="230" y="305" text-anchor="middle" class="mono-orange">IsBlockedIP + DialContext</text>
  <text x="230" y="327" text-anchor="middle" class="label">ip.To4() один раз без рекурсии</text>

  <rect x="430" y="135" width="340" height="235" rx="6" class="box-accent"/>
  <text x="600" y="166" text-anchor="middle" class="mono-blue">2. ЗАЩИТА API И АНТИ-REPLAY</text>
  <rect x="455" y="188" width="290" height="72" class="box"/>
  <text x="600" y="214" text-anchor="middle" class="mono-bold">HMAC-SHA256 до Nonce.Claim</text>
  <text x="600" y="236" text-anchor="middle" class="label">hex.DecodeString до записи в Redis</text>
  <rect x="455" y="278" width="290" height="70" class="box-dark"/>
  <text x="600" y="305" text-anchor="middle" class="mono-bold">CORS (Vary: Origin) + CSRF</text>
  <text x="600" y="327" text-anchor="middle" class="label">CrossOriginProtection + Headers</text>

  <rect x="800" y="135" width="340" height="235" rx="6" class="box"/>
  <text x="970" y="166" text-anchor="middle" class="mono-bold">3. СЕКРЕТЫ И SUPPLY CHAIN</text>
  <rect x="825" y="188" width="290" height="72" class="box-dark"/>
  <text x="970" y="214" text-anchor="middle" class="mono-bold">SecretString (slog.LogValuer)</text>
  <text x="970" y="236" text-anchor="middle" class="label">ReplaceAttr + mmap vs mlock</text>
  <rect x="825" y="278" width="290" height="70" class="box-accent"/>
  <text x="970" y="305" text-anchor="middle" class="mono-blue">Vault KMS + govulncheck + PIE</text>
  <text x="970" y="327" text-anchor="middle" class="label">Envelope Encryption + gosec</text>

  <rect x="60" y="398" width="1080" height="162" rx="6" class="box"/>
  <text x="600" y="428" text-anchor="middle" class="mono-bold">КОНВЕЙЕР ЗАЩИТЫ ВХОДЯЩЕГО И ИСХОДЯЩЕГО ПЕРИМЕТРА (STEP 06)</text>
  <rect x="95" y="454" width="240" height="80" class="box-dark"/>
  <text x="215" y="484" text-anchor="middle" class="mono-bold">Security Headers</text>
  <text x="215" y="508" text-anchor="middle" class="label">nosniff, DENY, Vary: Origin</text>
  <line x1="335" y1="494" x2="380" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="385" y="454" width="240" height="80" class="box-warm"/>
  <text x="505" y="484" text-anchor="middle" class="mono-orange">Anti-Replay + JSON Limit</text>
  <text x="505" y="508" text-anchor="middle" class="label">HMAC first, maxNesting 10k</text>
  <line x1="625" y1="494" x2="670" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="675" y="454" width="210" height="80" class="box-accent"/>
  <text x="780" y="484" text-anchor="middle" class="mono-blue">os.Root Sandbox</text>
  <text x="780" y="508" text-anchor="middle" class="label">Снапшоты без побега</text>
  <line x1="885" y1="494" x2="930" y2="494" class="line" marker-end="url(#arrow)"/>
  <rect x="935" y="454" width="175" height="80" class="box"/>
  <text x="1022" y="484" text-anchor="middle" class="mono-bold">SSRF Dialer</text>
  <text x="1022" y="508" text-anchor="middle" class="label">Блок 169.254/127.0</text>
'''
    },
    {
        "dir": "sources/7. Observability — метрики Prometheus, SLO, логирование и OpenTelemetry",
        "filename": "cover-module-07-observability-otel.svg",
        "code": "MOD 07",
        "title": "OBSERVABILITY: PROMETHEUS, SLO, SLOG И OPENTELEMETRY",
        "subtitle": "14 глав: кардинальность r.Pattern, Burn Rate 14.4 = 2%/ч, ленивый slog, W3C traceparent, Baggage и Exemplars",
        "caption": "Инженерная карта Модуля 7: три столпа наблюдаемости, связка метрик с трейсами через Exemplars и OpenTelemetry (project/step07/)",
        "alt": "Инженерный чертёж Модуля 7: Prometheus с r.Pattern, точный Burn Rate 14.4, log/slog и OpenTelemetry Tracing",
        "body": '''
  <rect x="60" y="135" width="335" height="235" rx="6" class="box-accent"/>
  <text x="227" y="166" text-anchor="middle" class="mono-blue">1. МЕТРИКИ И SLO</text>
  <rect x="85" y="188" width="285" height="72" class="box"/>
  <text x="227" y="214" text-anchor="middle" class="mono-bold">Prometheus + r.Pattern</text>
  <text x="227" y="236" text-anchor="middle" class="label">Unwrap() Flusher + Recording Rules</text>
  <rect x="85" y="278" width="285" height="70" class="box-warm"/>
  <text x="227" y="305" text-anchor="middle" class="mono-orange">SLO &amp; Burn Rate 14.4 = 2%/ч</text>
  <text x="227" y="327" text-anchor="middle" class="label">Явный селектор status=~"[23].."</text>

  <rect x="430" y="135" width="340" height="235" rx="6" class="box"/>
  <text x="600" y="166" text-anchor="middle" class="mono-bold">2. ЛОГИРОВАНИЕ SLOG</text>
  <rect x="455" y="188" width="290" height="72" class="box-dark"/>
  <text x="600" y="214" text-anchor="middle" class="mono-bold">Enabled() + LogValuer</text>
  <text x="600" y="236" text-anchor="middle" class="label">Обход eager-вычисления аргументов</text>
  <rect x="455" y="278" width="290" height="70" class="box"/>
  <text x="600" y="305" text-anchor="middle" class="mono-bold">ReplaceAttr + Vector / Loki</text>
  <text x="600" y="327" text-anchor="middle" class="label">4-методный декоратор + trace_id</text>

  <rect x="805" y="135" width="335" height="235" rx="6" class="box-warm"/>
  <text x="972" y="166" text-anchor="middle" class="mono-orange">3. ТРЕЙСИНГ OPENTELEMETRY</text>
  <rect x="830" y="188" width="285" height="72" class="box"/>
  <text x="972" y="214" text-anchor="middle" class="mono-bold">SemConv v1.26+ &amp; SetStatus</text>
  <text x="972" y="236" text-anchor="middle" class="label">RecordError + codes.Error + Link</text>
  <rect x="830" y="278" width="285" height="70" class="box-accent"/>
  <text x="972" y="305" text-anchor="middle" class="mono-blue">W3C traceparent + Baggage</text>
  <text x="972" y="327" text-anchor="middle" class="label">Exemplars: от графика к Jaeger/Tempo</text>

  <rect x="60" y="398" width="1080" height="162" rx="6" class="box"/>
  <text x="600" y="428" text-anchor="middle" class="mono-bold">ЕДИНАЯ КОРРЕЛЯЦИЯ СИГНАЛОВ В RAFTKV (STEP 07)</text>
  <rect x="95" y="454" width="285" height="80" class="box-accent"/>
  <text x="237" y="484" text-anchor="middle" class="mono-blue">Metric Exemplar</text>
  <text x="237" y="508" text-anchor="middle" class="label">Пик p99 → trace_id=...f92a</text>
  <line x1="380" y1="494" x2="450" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="455" y="454" width="290" height="80" class="box-warm"/>
  <text x="600" y="484" text-anchor="middle" class="mono-orange">Trace Waterfall (Tempo)</text>
  <text x="600" y="508" text-anchor="middle" class="label">Span статуса Error + SpanLink</text>
  <line x1="745" y1="494" x2="815" y2="494" class="line-orange" marker-end="url(#arrowOrange)"/>
  <rect x="820" y="454" width="285" height="80" class="box-dark"/>
  <text x="962" y="484" text-anchor="middle" class="mono-bold">JSON-лог в Loki/ClickHouse</text>
  <text x="962" y="508" text-anchor="middle" class="label">Тот же trace_id + причина отказа</text>
'''
    },
    {
        "dir": "sources/8. Алертинг, отладка распределённых систем, инциденты и постмортемы",
        "filename": "cover-module-08-alerting-incidents-sre.svg",
        "code": "MOD 08",
        "title": "АЛЕРТИНГ, ТРАБЛШУТИНГ, ИНЦИДЕНТЫ И ПОСТМОРТЕМЫ",
        "subtitle": "10 глав: дренаж AsyncLogHandler, Multi-window Burn Rate, cgroups и GOMEMLIMIT, kubectl debug, pprof и Postmortem",
        "caption": "Инженерная карта Модуля 8: от надёжных алертов и отладки Go в Kubernetes до Blameless Postmortem (v0.7.1-alerts)",
        "alt": "Инженерный чертёж Модуля 8: AsyncLogHandler, Multi-window Burn Rate, GOMEMLIMIT и automemlimit, kubectl debug и Postmortem",
        "body": '''
  <rect x="60" y="135" width="335" height="235" rx="6" class="box-warm"/>
  <text x="227" y="166" text-anchor="middle" class="mono-orange">1. СИМПТОМНЫЙ АЛЕРТИНГ</text>
  <rect x="85" y="188" width="285" height="72" class="box"/>
  <text x="227" y="214" text-anchor="middle" class="mono-bold">Multi-window Burn Rate</text>
  <text x="227" y="236" text-anchor="middle" class="label">5m AND 1h против Alert Fatigue</text>
  <rect x="85" y="278" width="285" height="70" class="box"/>
  <text x="227" y="305" text-anchor="middle" class="mono-orange">GC STW &gt; 0.05 (предел 1.0)</text>
  <text x="227" y="327" text-anchor="middle" class="label">Алерты на симптомы RED/USE</text>

  <rect x="430" y="135" width="340" height="235" rx="6" class="box-accent"/>
  <text x="600" y="166" text-anchor="middle" class="mono-blue">2. ДИАГНОСТИКА В ПРОДАКШЕНЕ</text>
  <rect x="455" y="188" width="290" height="72" class="box"/>
  <text x="600" y="214" text-anchor="middle" class="mono-bold">AsyncLogHandler + Recover()</text>
  <text x="600" y="236" text-anchor="middle" class="label">Дренаж пачки + stack в slog</text>
  <rect x="455" y="278" width="290" height="70" class="box-dark"/>
  <text x="600" y="305" text-anchor="middle" class="mono-bold">GOMEMLIMIT + automaxprocs</text>
  <text x="600" y="327" text-anchor="middle" class="label">Go 1.24 не читает memory.max сам</text>

  <rect x="805" y="135" width="335" height="235" rx="6" class="box"/>
  <text x="972" y="166" text-anchor="middle" class="mono-bold">3. ТРАБЛШУТИНГ И RCA</text>
  <rect x="830" y="188" width="285" height="72" class="box-dark"/>
  <text x="972" y="214" text-anchor="middle" class="mono-bold">kubectl debug &amp; --previous</text>
  <text x="972" y="236" text-anchor="middle" class="label">Эфемерные контейнеры + pprof</text>
  <rect x="830" y="278" width="285" height="70" class="box-warm"/>
  <text x="972" y="305" text-anchor="middle" class="mono-orange">Blameless Postmortem</text>
  <text x="972" y="327" text-anchor="middle" class="label">UTC Timeline + 5 Why + Action Items</text>

  <rect x="60" y="398" width="1080" height="162" rx="6" class="box"/>
  <text x="600" y="428" text-anchor="middle" class="mono-bold">ЦИКЛ РЕАГИРОВАНИЯ НА ИНЦИДЕНТ (MTTD → MTTR)</text>
  <rect x="90" y="454" width="215" height="80" class="box-warm"/>
  <text x="197" y="484" text-anchor="middle" class="mono-orange">1. Alert (Symptom)</text>
  <text x="197" y="508" text-anchor="middle" class="label">Burn Rate 14.4 сработал</text>
  <line x1="305" y1="494" x2="350" y2="494" class="line-orange" marker-end="url(#arrowOrange)"/>
  <rect x="355" y="454" width="230" height="80" class="box-accent"/>
  <text x="470" y="484" text-anchor="middle" class="mono-blue">2. Triage &amp; Isolate</text>
  <text x="470" y="508" text-anchor="middle" class="label">/readyz=503 перед pprof</text>
  <line x1="585" y1="494" x2="630" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="635" y="454" width="225" height="80" class="box-dark"/>
  <text x="747" y="484" text-anchor="middle" class="mono-bold">3. Mitigate (Откат)</text>
  <text x="747" y="508" text-anchor="middle" class="label">Восстановление SLO</text>
  <line x1="860" y1="494" x2="905" y2="494" class="line" marker-end="url(#arrow)"/>
  <rect x="910" y="454" width="200" height="80" class="box"/>
  <text x="1010" y="484" text-anchor="middle" class="mono-bold">4. Postmortem</text>
  <text x="1010" y="508" text-anchor="middle" class="label">Системная броня в CI</text>
'''
    },
    {
        "dir": "sources/9. Linux в продакшене, Nginx, Envoy и контейнеризация Docker",
        "filename": "cover-module-09-linux-nginx-docker.svg",
        "code": "MOD 09",
        "title": "LINUX, NGINX, ENVOY И КОНТЕЙНЕРИЗАЦИЯ DOCKER",
        "subtitle": "14 глав: madvise, сигналы/gsignal, epoll vs hchan, AllThreadsSyscall, Nginx/Envoy, OverlayFS, PIE и distroless",
        "caption": "Инженерная карта Модуля 9: среда исполнения Go в ядре Linux, L7-прокси Nginx/Envoy и безопасные контейнеры (deploy/docker/, nginx/)",
        "alt": "Инженерный чертёж Модуля 9: ядро Linux и сигналы, Nginx/Envoy, OverlayFS, Multi-stage Docker с distroless и Delve",
        "body": '''
  <rect x="60" y="135" width="335" height="235" rx="6" class="box-dark"/>
  <text x="227" y="166" text-anchor="middle" class="mono-bold">1. ЯДРО LINUX ПОД GO</text>
  <rect x="85" y="188" width="285" height="72" class="box"/>
  <text x="227" y="214" text-anchor="middle" class="mono-bold">madvise + SIG_DFL (130/143)</text>
  <text x="227" y="236" text-anchor="middle" class="label">gsignal на sigaltstack, wb_workfn</text>
  <rect x="85" y="278" width="285" height="70" class="box-accent"/>
  <text x="227" y="305" text-anchor="middle" class="mono-blue">netpoller (epoll) ≠ hchan</text>
  <text x="227" y="327" text-anchor="middle" class="label">SetMaxThreads 10k при disk I/O</text>

  <rect x="430" y="135" width="340" height="235" rx="6" class="box-accent"/>
  <text x="600" y="166" text-anchor="middle" class="mono-blue">2. NGINX И ENVOY PROXY</text>
  <rect x="455" y="188" width="290" height="72" class="box"/>
  <text x="600" y="214" text-anchor="middle" class="mono-bold">Nginx: SO_REUSEPORT + #</text>
  <text x="600" y="236" text-anchor="middle" class="label">TLS 1.3, r.Host, без non_idempotent</text>
  <rect x="455" y="278" width="290" height="70" class="box-warm"/>
  <text x="600" y="305" text-anchor="middle" class="mono-orange">Envoy xDS + httputil.Rewrite</text>
  <text x="600" y="327" text-anchor="middle" class="label">Sidecar iptables + preStop drain</text>

  <rect x="805" y="135" width="335" height="235" rx="6" class="box-warm"/>
  <text x="972" y="166" text-anchor="middle" class="mono-orange">3. DOCKER И ИЗОЛЯЦИЯ</text>
  <rect x="830" y="188" width="285" height="72" class="box"/>
  <text x="972" y="214" text-anchor="middle" class="mono-bold">Namespaces + Cgroups v2</text>
  <text x="972" y="236" text-anchor="middle" class="label">OverlayFS, netgo vs netcgo</text>
  <rect x="830" y="278" width="285" height="70" class="box"/>
  <text x="972" y="305" text-anchor="middle" class="mono-orange">distroless (nonroot + CA)</text>
  <text x="972" y="327" text-anchor="middle" class="label">-buildmode=pie, pclntab, dlv stage</text>

  <rect x="60" y="398" width="1080" height="162" rx="6" class="box"/>
  <text x="600" y="428" text-anchor="middle" class="mono-bold">MULTI-STAGE СБОРКА RAFTKV (PROJECT/DEPLOY/DOCKER/DOCKERFILE)</text>
  <rect x="95" y="454" width="310" height="80" class="box-accent"/>
  <text x="250" y="484" text-anchor="middle" class="mono-blue">Stage 1: golang:1.24-alpine</text>
  <text x="250" y="508" text-anchor="middle" class="label">PIE + -s -w + сборка dlv</text>
  <line x1="405" y1="494" x2="455" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="460" y="454" width="320" height="80" class="box-dark"/>
  <text x="620" y="484" text-anchor="middle" class="mono-bold">Stage 2: distroless:nonroot</text>
  <text x="620" y="508" text-anchor="middle" class="label">UID 65532, CA certs, 0 shell</text>
  <line x1="780" y1="494" x2="830" y2="494" class="line-orange" marker-end="url(#arrowOrange)"/>
  <rect x="835" y="454" width="270" height="80" class="box-warm"/>
  <text x="970" y="484" text-anchor="middle" class="mono-orange">Stage 3: debug (Alpine + dlv)</text>
  <text x="970" y="508" text-anchor="middle" class="label">COPY --from=builder /go/bin/dlv</text>
'''
    },
    {
        "dir": "sources/10. Kubernetes, Service Mesh, деплой и финал RaftKV",
        "filename": "cover-module-10-k8s-mesh-raftkv-final.svg",
        "code": "MOD 10",
        "title": "KUBERNETES, SERVICE MESH И ФИНАЛ RAFTKV",
        "subtitle": "15 глав: gRPC L4/L7, своп ..data, Gateway API, StatefulSet, Cilium eBPF, Service Mesh, GitOps и финал RaftKV",
        "caption": "Инженерная карта Модуля 10: продакшен-оркестрация RaftKV в Kubernetes с Cilium eBPF, Gateway API и PDB (final/, deploy/k8s/)",
        "alt": "Инженерный чертёж Модуля 10: Control Plane Kubernetes, Gateway API, Cilium eBPF, StatefulSet RaftKV и финал тома",
        "body": '''
  <rect x="60" y="135" width="335" height="235" rx="6" class="box-accent"/>
  <text x="227" y="166" text-anchor="middle" class="mono-blue">1. KUBERNETES И СЕТИ</text>
  <rect x="85" y="188" width="285" height="72" class="box"/>
  <text x="227" y="214" text-anchor="middle" class="mono-bold">Control Plane + Dual-stack IPv6</text>
  <text x="227" y="236" text-anchor="middle" class="label">..data symlink hot-reload в Go</text>
  <rect x="85" y="278" width="285" height="70" class="box-warm"/>
  <text x="227" y="305" text-anchor="middle" class="mono-orange">Cilium eBPF + Gateway API</text>
  <text x="227" y="327" text-anchor="middle" class="label">gRPC L7 балансировка без pinning</text>

  <rect x="430" y="135" width="340" height="235" rx="6" class="box"/>
  <text x="600" y="166" text-anchor="middle" class="mono-bold">2. STATEFUL И SERVICE MESH</text>
  <rect x="455" y="188" width="290" height="72" class="box-dark"/>
  <text x="600" y="214" text-anchor="middle" class="mono-bold">StatefulSet + Headless + PDB</text>
  <text x="600" y="236" text-anchor="middle" class="label">OrderedReady ждёт /readyz пода</text>
  <rect x="455" y="278" width="290" height="70" class="box-accent"/>
  <text x="600" y="305" text-anchor="middle" class="mono-blue">NetworkPolicy + Ambient Mesh</text>
  <text x="600" y="327" text-anchor="middle" class="label">Default Deny + automaxprocs (CFS)</text>

  <rect x="805" y="135" width="335" height="235" rx="6" class="box-warm"/>
  <text x="972" y="166" text-anchor="middle" class="mono-orange">3. ДЕПЛОЙ И ФИНАЛ</text>
  <rect x="830" y="188" width="285" height="72" class="box"/>
  <text x="972" y="214" text-anchor="middle" class="mono-bold">Canary + app_build_info</text>
  <text x="972" y="236" text-anchor="middle" class="label">GitOps, CI/CD, без TOCTOU/утечек</text>
  <rect x="830" y="278" width="285" height="70" class="box"/>
  <text x="972" y="305" text-anchor="middle" class="mono-orange">RaftKV v1.0.0 (final/)</text>
  <text x="972" y="327" text-anchor="middle" class="label">Raft + mTLS + RBAC + OTel + K8s</text>

  <rect x="60" y="398" width="1080" height="162" rx="6" class="box"/>
  <text x="600" y="428" text-anchor="middle" class="mono-bold">PRODUCTION-ТОПОЛОГИЯ RAFTKV В KUBERNETES</text>
  <rect x="90" y="454" width="235" height="80" class="box-accent"/>
  <text x="207" y="484" text-anchor="middle" class="mono-blue">Gateway + HTTPRoute</text>
  <text x="207" y="508" text-anchor="middle" class="label">90% stable / 10% canary</text>
  <line x1="325" y1="494" x2="380" y2="494" class="line-blue" marker-end="url(#arrowBlue)"/>
  <rect x="385" y="454" width="370" height="80" class="box-warm"/>
  <text x="570" y="484" text-anchor="middle" class="mono-orange">StatefulSet: raftkv-0 · raftkv-1 · raftkv-2</text>
  <text x="570" y="508" text-anchor="middle" class="label">mTLS SPIFFE · PDB minAvailable=2 · NetPol</text>
  <line x1="755" y1="494" x2="810" y2="494" class="line-orange" marker-end="url(#arrowOrange)"/>
  <rect x="815" y="454" width="295" height="80" class="box-dark"/>
  <text x="962" y="484" text-anchor="middle" class="mono-bold">Prometheus + OTel + Loki</text>
  <text x="962" y="508" text-anchor="middle" class="label">Burn Rate 14.4 · Trace Waterfall</text>
'''
    },
]


def main() -> int:
    for item in COVERS:
        media_dir = os.path.join(ROOT, item["dir"], "media")
        os.makedirs(media_dir, exist_ok=True)
        svg_path = os.path.join(media_dir, item["filename"])
        svg_text = HEADER + item["body"] + footer_block(item["code"], item["title"], item["subtitle"])
        ET.fromstring(svg_text)
        with open(svg_path, "w", encoding="utf-8", newline="\n") as fp:
            fp.write(svg_text)

        credits_path = os.path.join(media_dir, "credits.toml")
        entry = {
            "caption": item["caption"],
            "alt": item["alt"],
            "author": "go-textbook-v2 (собственная схема, стиль инженерного чертежа)",
            "license": "own",
            "source": "book/tools/generate_covers.py",
            "invert_dark": True,
        }
        block = credits_block(item["filename"], entry, [f"{item['code']}: обложка раздела"])
        write_credits(credits_path, item["filename"], block)
        load_credits(credits_path)
        size_kb = os.path.getsize(svg_path) / 1024.0
        print(f"OK {item['filename']} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
