---
name: ees-re-intake
description: Gates R0 and R1 of the reverse-engineering track. Establish scope, legality and fixity for a target before any analysis. Use when the user wants to understand, take apart or rebuild existing software, a file format, a protocol or firmware.
argument-hint: "[case id] [target path or url]"
---
# R0 Scope, R1 Fixity

1. Scope (R0): copy cases/_template/ to cases/<id>/ and fill SCOPE.md. What the target is; who owns it; why the user may examine it (their own software, a licensed copy for interoperability, a public sample); the goal (understand a format, interoperate, rebuild behaviour); allowed actions (static only, run in a VM, capture their own traffic); forbidden actions.
   If the purpose involves bypassing DRM, licensing, anti-cheat, logins or access controls, stop and say no.
2. Mode: clean-room (observe visible behaviour only) or deep (read code and files for private study). Default to clean-room for anything that will be redistributed.
3. Fixity (R1): the user copies the target into cases/<id>/original/ (the agent cannot write there). Record SHA-256, size, filename, source, date and tool versions in FIXITY.md. Never modify originals; work on copies in cases/<id>/work/.
4. Classify: .NET assembly, native PE or ELF, JavaScript or Electron app, web app, Android APK, firmware or controller image, file-format corpus, network capture.
5. Exit evidence: SCOPE.md approved by the user, FIXITY.md complete.

Tell the user that the evidence tools are loaded per session: they start it with `ees re` from the project root.
