# 付費版官網公開宣稱（第三十五輪對照基準）

張書維裁決（2027-01-01）：「我不用買付費版，只要付費版說明有寫進去的我就做到更好」。
基準＝官網公開說明逐項核對：宣稱原文、我們實測數字、是否超過宣稱。
不買付費版、不拆核心、不找破解版。

來源（2027-01-01 查證）：
- https://www.vb-decompiler.org/order.htm （功能表，頁面 Updated 2026-11-05）
- https://www.vb-decompiler.org/faq.htm
- https://www.vb-decompiler.org/help/description.htm
- https://www.vb-decompiler.org/Products.htm

## 官網功能表宣稱原文（order.htm，付費版 Single Developer $249 起）

1. Decompiling of the forms (frm and frx) and user controls (ctl, ctx)
2. Code decompilation for the P-Code compiled applications. Recovery pseudocode to the standard Visual Basic instructions with the highest success rate. Processing COM OLE objects, API calls, etc.
3. Native Code procedures disassembling (with a powerful Pentium Pro disassembler, with support of the MMX and FPU instruction sets)
4. Partially Native Code decompilation (using code emulation engine)
5. Disassembling and decompiling .NET code (Visual Basic, Visual C#, and other .NET-compatible languages) into MS IL and C# code
6. Universal x86 unpacker for packed applications (supported UPX, NSPack, and other popular compressing tools)
7. Two decompilation schemes (with and without stack parsing)
8. Recovery and edit the String References with Unicode support
9. Syntax coloring in decompiled code
10. Recovery API calls. Recovery prototypes of most standard Win32 APIs
11. Fast decompilation scheme
12. Anti-decompilation features to protect your software (obfuscator)
13. Powerful HEX Editor with Copy/Paste and Undo/Redo features
14. Save a decompiled data to a single file
15. Save the procedures list to the MAP file, IDA script, or the HIEW Names file
16. Tracing code from procedures and functions of Native Code compiled Visual Basic 5.0/6.0 applications. Code will not start and will be emulated by VB Decompiler.（Tracing 版 $379）
17. Get an Analytic Report on the areas (procedures and functions) of the program that perform various manipulations with files, the registry, windows, and processes, as well as using service functions of Visual Basic to call functions by name (CallByName) and direct access to memory addresses (VarPtr).（Analytic 版 $599）

## FAQ 量化宣稱原文

- P-Code (VB6): High success rate (up to 85%). Logic is mostly restored.
- .NET (C#/VB.NET): Very high success rate (up to 95%). Code is decompiled into readable C#.
- Native Code (VB6): Medium success rate, hardest to decompile. You get a partially recovered Visual Basic code (up to 75% recovery).
- AI Helper (v12.6+): LLM local (Ollama, e.g. Qwen3) post-process, rename variables, convert Goto to While/For, clean syntax.
- String References edit: new string length cannot exceed original length.
- Export MAP / IDC (IDA) / NAMET (HIEW).
- .NET full support x86 and x64 assemblies; VB6 only 32-bit.
- Specialized for VB 5.0/6.0 and C# .NET; Delphi/C++ unsupported warning.（我們多 VB1–VB4，宣稱外加分項）
- Tracing: emulate execution without running, step instructions, watch registers (EAX, EBX...), stack changes.

## description.htm 宣稱要點

- VB5/6 P-Code reconstructs VB statements; Native disassembles x86 + internal emulator + runtime signatures + heuristics; .NET CIL disassembly + decompile supported IL patterns into C#-like code, native x86/x64 in .NET assemblies disassembled; no .NET runtime/Reflection required.
- Procedure/text search, cross-references, variable renaming, String References.
- Visual viewer reconstructs classic VB forms, .NET Windows Forms, WPF windows/pages/user controls from BAML.
- Tracing licenses: step-by-step emulation of VB5/6 Native and P-Code. Analytic: categorized reports VB5/6 and .NET. AI Helper Ollama/OpenAI.
