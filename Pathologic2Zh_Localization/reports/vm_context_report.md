# VirtualMachine 语境抽取报告

语境来自各 VM 项目的 XML 对象图（Speech、Reply、Parameter、MindMap、Talking 等）。脚本只读取游戏数据，不会修改游戏文件；所有输出都写入工作目录。
Reply 的 `speaker` 是玩家角色，`parent_speech_speaker` 是对话对象；`Reply` 的 `speaker` 并不表示该台词由 NPC 说出。

## 总览

| 计数 | 值 |
|---|---:|
| ids | 26310 |
| effective | 21940 |
| referenced | 22389 |
| effective_referenced | 21190 |

## 按项目

### PathologicSandbox

| 计数 | 值 |
|---|---:|
| 唯一 GameString | 21017 |
| 可翻译条目 | 18964 |
| 有直接引用 | 19176 |
| 有效且有直接引用 | 18280 |
| 无可解析引用（含旧数据） | 1841 |

| 语境类型（主语境） | 条目数 | 其中可翻译 |
|---|---:|---:|
| unreferenced | 1841 | 684 |
| parameter | 2385 | 1509 |
| speech | 5089 | 5082 |
| reply | 11030 | 11017 |
| mindmap_content | 664 | 664 |
| mindmap_title | 8 | 8 |

| 引用来源 | 引用次数 |
|---|---:|
| MindMap | 8 |
| MindMapNodeContent | 664 |
| Parameter | 2387 |
| Reply | 11030 |
| Speech | 5089 |

### 源语言可用性（按主语境）

| 主语境 | both | en_only | ru_only | unusable |
|---|---:|---:|---:|---:|
| unreferenced | 199 | 229 | 256 | 0 |
| speech | 5037 | 0 | 45 | 0 |
| reply | 10937 | 1 | 79 | 0 |
| mindmap_content | 662 | 0 | 2 | 0 |
| parameter | 1485 | 1 | 23 | 0 |
| mindmap_title | 8 | 0 | 0 | 0 |

### 高频说话者（Speech / Reply）

- Artemy Burakh: 11030
- CharactersCrowdPassers: 203
- Changeling: 170
- Aglaya: 158
- Bad Grief: 153
- Lara: 153
- Foreman Oyun: 148
- Bachelor: 146
- Rubin: 145
- Notkin: 127
- Sticky: 125
- Mishka: 124
- Mark Bessmertnik Deaths: 121
- Kapella: 117
- Aspity: 106

### 高频对话场景

- D10_Aglaya_PH_02: 93
- D1 Notkin_Black Mark: 91
- D11_Changeling_Cape: 86
- D7_Aglaya_Meeting: 84
- D2-3 AnyKid For Kapella: 77
- D8_Kapella_Hatching: 74
- Trader_WhatDidYouJustSay: 73
- D10_Aglaya_Escape_01: 67
- LockStockCaptive_IAmBurakh: 66
- D12_Mark Bessmertnik_Final: 66
- D11_Mark_Bad Ending: 65
- D9_Block_UM: 64
- D9_Aglaya_PH_01: 62
- Foreman Oyun_UM_02: 61
- D11_Bachelor_At Lara: 60

### MarbleNest

| 计数 | 值 |
|---|---:|
| 唯一 GameString | 4217 |
| 可翻译条目 | 2445 |
| 有直接引用 | 2672 |
| 有效且有直接引用 | 2383 |
| 无可解析引用（含旧数据） | 1545 |

| 语境类型（主语境） | 条目数 | 其中可翻译 |
|---|---:|---:|
| parameter | 730 | 442 |
| reply | 1285 | 1285 |
| speech | 609 | 608 |
| unreferenced | 1545 | 62 |
| mindmap_content | 47 | 47 |
| mindmap_title | 1 | 1 |

| 引用来源 | 引用次数 |
|---|---:|
| MindMap | 1 |
| MindMapNodeContent | 47 |
| Parameter | 730 |
| Reply | 1285 |
| Speech | 609 |

### 源语言可用性（按主语境）

| 主语境 | both | en_only | ru_only | unusable |
|---|---:|---:|---:|---:|
| parameter | 442 | 0 | 0 | 0 |
| reply | 1285 | 0 | 0 | 0 |
| speech | 608 | 0 | 0 | 0 |
| unreferenced | 62 | 0 | 0 | 0 |
| mindmap_content | 47 | 0 | 0 | 0 |
| mindmap_title | 1 | 0 | 0 | 0 |

### 高频说话者（Speech / Reply）

- Daniil Dankovsky: 1285
- CharactersCrowdPassers: 79
- Ospina: 38
- Sticky: 35
- ClerksCharacters: 31
- Shrew: 27
- NeighbourKid: 21
- Tragedian_Talker: 20
- FinalExecutor: 17
- Marat: 16
- BoyForPharmacy: 15
- Helper_4_Plague: 15
- Dora: 15
- Georgy Kain: 14
- NazloSleepyHead: 13

### 高频对话场景

- Tragedian_Talker_Excellency: 56
- Ospina_Soothsayer: 55
- Белка_Meeting: 48
- FinalExecutor_Exam: 43
- Georgy Kain_НОВЫЙ: 40
- Lereps_Executor_talking_399: 37
- Clerk_2_НОВЫЙ: 37
- Marat_НОВЫЙ: 36
- Clerk_1_НОВЫЙ: 36
- NazloSleepyHead_НОВЫЙ: 34
- Executor_talking_Plague: 33
- Dora_НОВЫЙ: 33
- Sticky_NaughtyChildren_Secondary: 33
- TragedianForIsolator_НОВЫЙ: 32
- Helper_4_Plague_Briefing: 32

### PathologicHaruspexIntro

| 计数 | 值 |
|---|---:|
| 唯一 GameString | 535 |
| 可翻译条目 | 280 |
| 有直接引用 | 284 |
| 有效且有直接引用 | 276 |
| 无可解析引用（含旧数据） | 251 |

| 语境类型（主语境） | 条目数 | 其中可翻译 |
|---|---:|---:|
| parameter | 124 | 116 |
| speech | 47 | 47 |
| reply | 105 | 105 |
| unreferenced | 251 | 4 |
| mindmap_title | 1 | 1 |
| mindmap_content | 7 | 7 |

| 引用来源 | 引用次数 |
|---|---:|
| MindMap | 1 |
| MindMapNodeContent | 7 |
| Parameter | 124 |
| Reply | 105 |
| Speech | 47 |

### 源语言可用性（按主语境）

| 主语境 | both | en_only | ru_only | unusable |
|---|---:|---:|---:|---:|
| parameter | 116 | 0 | 0 | 0 |
| speech | 47 | 0 | 0 | 0 |
| reply | 105 | 0 | 0 | 0 |
| unreferenced | 4 | 0 | 0 | 0 |
| mindmap_title | 1 | 0 | 0 | 0 |
| mindmap_content | 7 | 0 | 0 | 0 |

### 高频说话者（Speech / Reply）

- Artemy Burakh: 105
- DiceCompanion: 8
- TalkingExecutor: 7
- OpponentOdongh: 7
- WakeUpCompanion: 6
- StartingCompanion: 5
- AlmostThereCompanion: 5
- Thirsty_Marta: 3
- Water_Companion: 3
- Doghead_Talking_1: 3

### 高频对话场景

- DiceCompanion_RollTheDice: 28
- TalkingExecutor_HaveSomePills: 22
- OpponentOdongh_Before: 20
- StartingCompanion_WakeUpBuddy: 18
- StartingCompanion_KeepQuiet: 16
- AlmostThereCompanion_AlmostThere: 15
- Thirsty_Marta_BringMeWater: 10
- Water_Companion_GrabWaterAndGo: 9
- Doghead_Talking_HollywoodIntro: 8
- OpponentOdongh_After: 6

### PathologicPlagueIntro

| 计数 | 值 |
|---|---:|
| 唯一 GameString | 541 |
| 可翻译条目 | 251 |
| 有直接引用 | 257 |
| 有效且有直接引用 | 251 |
| 无可解析引用（含旧数据） | 284 |

| 语境类型（主语境） | 条目数 | 其中可翻译 |
|---|---:|---:|
| speech | 37 | 37 |
| reply | 68 | 68 |
| parameter | 149 | 143 |
| unreferenced | 284 | 0 |
| mindmap_content | 2 | 2 |
| mindmap_title | 1 | 1 |

| 引用来源 | 引用次数 |
|---|---:|
| MindMap | 1 |
| MindMapNodeContent | 2 |
| Parameter | 149 |
| Reply | 68 |
| Speech | 37 |

### 源语言可用性（按主语境）

| 主语境 | both | en_only | ru_only | unusable |
|---|---:|---:|---:|---:|
| speech | 35 | 0 | 2 | 0 |
| reply | 64 | 0 | 4 | 0 |
| parameter | 143 | 0 | 0 | 0 |
| mindmap_content | 2 | 0 | 0 | 0 |
| mindmap_title | 1 | 0 | 0 | 0 |

### 高频说话者（Speech / Reply）

- Artemy Burakh: 68
- Officer PlagueIntro: 8
- Block PlagueIntro: 7
- Mark PlagueIntro: 7
- Aglaya PlagueIntro: 5
- AspityPlagueIntro: 3
- Bachelor PlagueIntro: 2
- Changelling PlagueIntro: 2
- Executor PlagueIntro: 2
- RatProphet: 1

### 高频对话场景

- Block PlagueIntro: 22
- Officer PlagueIntro: 22
- Mark PlagueIntro_Theater: 14
- Aglaya PlagueIntro_Cathedral: 13
- AspityPlagueIntro: 9
- Bachelor PlagueIntro: 6
- Changelling PlagueIntro_talking_4: 6
- Mark PlagueIntro_Cathedral: 6
- Executor PlagueIntro: 4
- RatProphet_talking_13: 3

## 示例

### unreferenced

- id: `vm:PathologicSandbox:6192354999753851`
- summary: Unreferenced | parent=Item:KidsMedecine_Entity
- en: Panacea
- ru: Ха-ха

### parameter

- id: `vm:PathologicSandbox:6192354999814051`
- summary: Parameter | owner=Character:FoodTrader | field=ObjectName
- en: 
- ru: 

### speech

- id: `vm:PathologicSandbox:6192354999869451`
- summary: Speech | speaker=Aspity | scene=D2-3 Aspity_Funeral_Meeting | node=D2-3 Aspity_Funeral_Meeting_speech
- en: We shall speak later. We have much to talk about. Not here.
- ru: Мы с тобой поговорим потом. Это будет длинный разговор. Не здесь.

### reply

- id: `vm:PathologicSandbox:6192354999869452`
- summary: Reply | speaker=Artemy Burakh | replying_to=Aspity | scene=D2-3 Aspity_Funeral_Meeting | parent_node=D2-3 Aspity_Funeral_Meeting_speech | order=0
- en: Greetings, ekhene, how fares your kine? Who might you be?
- ru: Как поживает ваш скот, эхэнэ. Ты кто?

### mindmap_content

- id: `vm:PathologicSandbox:6192354999872953`
- summary: MindMapNodeContent | map=Act I | node=Mission | type=NODE_CONTENT_TYPE_INFO | number=0
- en: I was summoned back to my hometown by a distressing letter from my father. I should hurry home.
- ru: Я вернулся в родной город из-за тревожного письма отца. Пора поспешить домой.

### mindmap_title

- id: `vm:PathologicSandbox:6192355000110651`
- summary: MindMap.Title | map_id=11540297949075626 | name=Pathologic_MindMap_D2-3
- en: Act II
- ru: Акт II

