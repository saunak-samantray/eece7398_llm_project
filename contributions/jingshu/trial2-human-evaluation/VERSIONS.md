# Configuration provenance and side-by-side CLI plan

The first published Trial 2 batch has a machine-written experiment record at dataset-build/stage5-eval/trial2-p1.json.experiment.json. Its recorded model, CLI version, effort and thinking are exactly the contents of trial2-pins.saunak-proposed.json. The preflight reports 2.1.326 (Claude Code), binary SHA-256 b6b3647d981130dc44fc670846ae97b6cde531ffb667cf9c4d17cfcafb38cb37 and auth route sign_in. Its repository stamp is 987c410fa85484463d7151ecfbf9d873efa0fb31 with dirty=true. The commit alone cannot reproduce uncommitted changes. Request a diff or archive from the run owner. All 27 first-batch rows report claude-opus-5 in model usage; effort and thinking are launch settings with no independent per-response telemetry in this check. Check all later batch records and hashes before claiming uniformity across 228 runs.

The latest TRIAL2-START-MESSAGE.md explicitly requests 2.1.326 and describes a concern about multi-value --allowedTools on later versions. The archived 2.1.326 run is evidence for that exact build. We did not test cross-version model execution.

The existing ~/trial2-pins.json resolves to an earlier T9 experiment configuration with cli_version 2.1.337. Keep that versioned file and link in place during human rating. If the team later needs a reproduction environment, stage the supplied four-field JSON in a fresh, versioned T9 directory, compare all keys with the relevant experiment sidecar, then point the reproduction job's --experiment-config at that copy. Any later change to the home symlink should preserve the 2.1.337 file and be a separate, explicit activation. No pins change or CLI installation is needed to rate explanations.

## Installation feasibility (future operator procedure)

Linux x86_64 native builds can coexist as separate files. At inspection the user's normal launcher pointed to ~/.local/share/claude/versions/2.1.337. The official 2.1.326 release manifest lists a 371429904-byte linux-x64 binary with SHA-256 matching Saunak's preflight. The detached manifest signature was verified against the published release signer fingerprint: 31DD DE24 DDFA B679 F42D 7BD2 BAA9 29FF 1A7E CACE. This check downloaded only public release metadata. The 2.1.326 binary itself has not been downloaded or executed.

If a later reproduction needs it, use a new directory on T9 for the executable, verification files and empty version-check HOME. Download the signed version manifest and release key according to the official guide; verify the primary signing fingerprint and signature in a separate GNUPGHOME. Download the binary from https://downloads.claude.ai/claude-code-releases/2.1.326/linux-x64/claude to that directory. Verify the digest against the signed manifest and the recorded host digest before granting execute permission. Do not run a default global or user installer, change PATH globally, replace ~/.local/bin/claude, share a personal config directory, or invoke login. After verification, a metadata-only check can use:

```bash
mkdir -m 700 -p "$TOOL_DIR/version-home"
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME="$TOOL_DIR/version-home" \
  CLAUDE_CONFIG_DIR="$TOOL_DIR/version-home/.config" CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
  "$TOOL_DIR/claude" --version
```

Expected output: 2.1.326 (Claude Code). The current agents.py selects Path.home()/'.local/bin/claude'. A second binary on disk or a shell PATH change will not retarget that runner. Any future runner use needs a team-reviewed process-specific executable selection or dedicated environment and the usual full preflight. An authorized sign-in route on another machine is not permission to copy OAuth material or inspect any personal key. The human evaluation tools use Python's standard library and have no Claude, Codex, credential or network dependency.

[Official installation and signature instructions](https://code.claude.com/docs/en/setup)
