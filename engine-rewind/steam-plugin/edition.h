/* One target per build. Host paths and external metadata never select a profile. */
#ifndef FVP_STEAM_EDITION_H
#define FVP_STEAM_EDITION_H

#ifdef FVP_STEAM_EH
/* EH 0.2.0-beta.1, host commit bf79c89. */
#define GAME_EXE "HoshimemoEH_HD.exe"
#define ENGINE_SIZE 762368
#define ENGINE_SHA "fd3a2e03eb4069acf26b67c09ab41e2a3c62682c10b7e591670a502ca7d2631f"
#define SCRIPT_NAME "HoshimemoEH_HD.hcb"
#define SCRIPT_SIZE 1844086
#define SCRIPT_SHA "86aa7e7d30b083114d88cf5599677384065b32711bb6bc92870d1c6374cb680e"
#define LEGACY_SIZE 1845403
#define LEGACY_SHA "be7435f3c2706cbfdb6b9929f6404675e7ebc5aace5e6d2a64996f4974daaea6"
#define SAVE_FOLDER L"FAVORITE\\Hoshizora no Memoria Eternal Heart HD"
#define HISTORY_FOLDER L"FVP-Text-Jump\\Steam-2138000\\zh-CN\\86aa7e7d"
#define STEAM_LAYOUT {2, 3450, 549197, 549237, 549277, 549317, 549357, 549990, 977, 988, 985}
#else
/* HoshiMemo CN HD Port 0.2.0-beta.2. */
#define GAME_EXE "HoshiMemo_HD.exe"
#define ENGINE_SIZE 625664
#define ENGINE_SHA "81a156e0a76b140b7f1aa4d97e363882a3c1bd5699d297c9e21c807104a687bb"
#define SCRIPT_NAME "scn.hcb"
#define SCRIPT_SIZE 4787586
#define SCRIPT_SHA "6c9d8c50f2fa59dbfe9180528aa9e21bccac163979b99f7f5a8e86f1870fb98e"
#define LEGACY_SIZE 4788907
#define LEGACY_SHA "83a7aa84503e07148f0a445c76f88d9b3243332b1e99a9f17bbac4c0e30f9b56"
#define SAVE_FOLDER L"FAVORITE\\Hoshizora no Memoria HD"
#define HISTORY_FOLDER L"FVP-Text-Jump\\Steam-715580\\zh-CN\\6c9d8c50"
#define STEAM_LAYOUT {2, 3067, 525772, 525812, 525852, 525892, 525932, 526565, 976, 987, 984}
#endif
#endif
