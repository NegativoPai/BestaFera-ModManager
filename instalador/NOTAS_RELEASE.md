## Download

- **BestaFera-ModManager-x.y.z-Setup.exe**: instalador. Não pede administrador, e o desinstalador não deixa nada para trás.
  Installer. No administrator rights needed, and the uninstaller leaves nothing behind.

## Como conferir / How to verify

Estes arquivos foram gerados pelo GitHub Actions a partir do código deste repositório.
These files were built by GitHub Actions from this repository's source code.

1. Compare o SHA-256 com o `SHA256SUMS.txt` / Compare the SHA-256 with `SHA256SUMS.txt`:
   `Get-FileHash .\BestaFera-ModManager-x.y.z-Setup.exe -Algorithm SHA256`
2. Confira o atestado de origem / Check the build provenance:
   `gh attestation verify .\BestaFera-ModManager-x.y.z-Setup.exe --repo NegativoPai/BestaFera-ModManager`

O app ainda não tem assinatura digital paga: o SmartScreen pode mostrar "Editor desconhecido".
The app has no paid code-signing certificate yet: SmartScreen may show "Unknown publisher".
