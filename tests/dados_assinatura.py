"""Assinaturas de verdade, geradas com o ssh-keygen do OpenSSH 9.6 para os testes.

Chaves só de teste (a privada não está no repositório nem é necessária). Para refazer:
    ssh-keygen -t ed25519 -N "" -f a
    ssh-keygen -Y sign -f a -n bestafera-modmanager-release somas.txt
"""

import hashlib

NOME = "BestaFera-ModManager-9.9.9-Setup.exe"
SETUP = b"instalador da versao nova"
SHA = hashlib.sha256(SETUP).hexdigest()

CHAVE_CONFIADA = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIB+nrGqdku5VjuowOQ9c77Vg+eRK2BPgNArKIqiY8yHK teste-confiada"
CHAVE_ESTRANHA = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKaLIJRr+Z4GARq2kCiiTLfFIIGNo9YcApW95XKiQ9Po teste-estranha"

SOMAS = ("%s  %s\n" % (SHA, NOME)).encode()
SOMAS_OUTRO_HASH = ("%s  %s\n" % ("b" * 64, NOME)).encode()

ASSINATURA = b"""-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgH6esap2S7lWO6jA5D1zvtWD55E
rYE+A0CsoiqJjzIcoAAAAcYmVzdGFmZXJhLW1vZG1hbmFnZXItcmVsZWFzZQAAAAAAAAAG
c2hhNTEyAAAAUwAAAAtzc2gtZWQyNTUxOQAAAEBWZU92nHvXsOXrGm66PimebQz95s4TK9
6LwbAnT+9uAPYG2nXRsDBY6E1XVcOQdZFyPO3ZVwwI0LXlKkmkvAoB
-----END SSH SIGNATURE-----
"""
ASSINATURA_OUTRO_HASH = b"""-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgH6esap2S7lWO6jA5D1zvtWD55E
rYE+A0CsoiqJjzIcoAAAAcYmVzdGFmZXJhLW1vZG1hbmFnZXItcmVsZWFzZQAAAAAAAAAG
c2hhNTEyAAAAUwAAAAtzc2gtZWQyNTUxOQAAAEBqwqFpMfTpnzCF3FbPY+I7xUWrT6ckXF
iZa3zYqZ8SQX59hFEG3tnQCYi7irRQ6/M+BXKzvHoabLzDNd8Rd4sL
-----END SSH SIGNATURE-----
"""
# mesma chave e mesmo arquivo, mas com o namespace "git" (como num commit assinado)
ASSINATURA_OUTRO_NAMESPACE = b"""-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgH6esap2S7lWO6jA5D1zvtWD55E
rYE+A0CsoiqJjzIcoAAAADZ2l0AAAAAAAAAAZzaGE1MTIAAABTAAAAC3NzaC1lZDI1NTE5
AAAAQAZU8Sc+pRja5stFAnDr3QYX3QahB5tCoVnjK5aJFwRzVPp5/bekEzAVHOG5tMak+m
7qojw/J0EW7m4lf2FCJwQ=
-----END SSH SIGNATURE-----
"""
# namespace certo, chave que o app não conhece
ASSINATURA_CHAVE_ESTRANHA = b"""-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgposglGv5ngYBGraQKKJMt8UggY
2j1hwClb3lcqJD0+gAAAAcYmVzdGFmZXJhLW1vZG1hbmFnZXItcmVsZWFzZQAAAAAAAAAG
c2hhNTEyAAAAUwAAAAtzc2gtZWQyNTUxOQAAAEDlcuFJB4SakcUpiBzwCf1n1mBt0gLase
FuQLwQq9cZSV/8SV+o1zQ9+ragx1TDx6cTg0+kiX4d0fagmFlH3+gF
-----END SSH SIGNATURE-----
"""
