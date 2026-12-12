#!/usr/bin/env python3
"""
Script genérico de backup para Linux (Local ou Remoto via SSH).
Manual de uso:

1. Requisitos do Sistema Operacional (Linux)
    
    1.1. Python 3 (python3): Recomendado Python 3.8 ou superior 
    (o script usa tipagem como list[str], suportada nativamente a partir do Python 3.9).
        
        Verifique a versão do seu python:
        #python3 --version
        Atualize caso necessário:
        #sudo apt update && sudo apt install --only-upgrade python3

    1.2. rsync: Obrigatório para a cópia incremental local ou remota.
        Verifique a versão do seu rsync
        #rsync --version


    1.3. Cliente OpenSSH (openssh-client): Necessário para o modo "ssh".
        Devido a vários fatores criei um procedimento de ssh separado.
        ---Preencher---criar/ver meu pocedimento de SSH. 

        SSH sem senha: 
        Use autenticação por chave (ssh-keygen + ssh-copy-id). 
        ---Preencher---Procedimento para criar chave e configurar no cliente e servidor.

        O parâmetro BatchMode=yes evita que o script fique travado aguardando senha interativa 
        em tarefas automáticas.

        Verifique a versão do seu ssh.
        #ssh -V 
        Instale ou atualize o client do ssh caso necessário:
        #sudo apt update && sudo apt install openssh-client 
        Instale ou atualize o server do ssh caso necessário:
        #sudo apt install openssh-server
        Verifique o funcionamento do server:
        #sudo systemctl status ssh
        Configure o ssh server e inicialize:
        ---Preencher---para linux e mac
        ---Preencher--- para Windows
        Iniciar o serviço
        #sudo systemctl start ssh
        


    1.4. Permissões de leitura e escrita: 
        Permissão de leitura na ORIGEM, de escrita no DESTINO_LOCAL (ou DESTINO_REMOTO) e no 
        diretório do ARQUIVO_LOG 
        (ex.: /var/log exige privilégios adequados ou uso de um caminho dentro do /home do usuário).
        Crie um novo usuário só para o backup e de as permissões nas pastas só para ele.
        ---Preencher---Procedimento.


    1.5. Atualização Genérica.
        #sudo apt update
        #sudo apt install -y python3 rsync openssh-client


    1.6. Agendamento no Linux: 
        Dê permissão de execução (chmod +x backup_generico.py) 
        Agende no cron ou em um systemd timer conforme a frequência desejada.
        ---Preencher---Procedimento


"""

import logging
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# ==============================================================================
# CONFIGURAÇÃO INICIAL (EDITE AQUI)
# ==============================================================================

# Modo de operação: "local" ou "ssh"
MODO_BACKUP = "local"

# Origem (sempre um caminho local no Linux, ex: "/etc", "/home/usuario/dados")
ORIGEM = "/home/usuario/dados"

# --- Configurações para MODO_BACKUP = "local" ---
DESTINO_LOCAL = "/mnt/backup/dados"

# --- Configurações para MODO_BACKUP = "ssh" ---
SSH_USUARIO = "usuario_remoto"
SSH_HOST = "192.168.1.50"
SSH_PORTA = 22
DESTINO_REMOTO = "/srv/backups/dados"
SSH_CHAVE_PRIVADA = ""  # Opcional, ex: "/home/usuario/.ssh/id_ed25519"

# Opções gerais de backup
CRIAR_SUBPASTA_DATA = False          # True gera subpasta YYYY-MM-DD_HH-MM-SS
EXCLUIR_REMOVIDOS_NO_DESTINO = False # True adiciona --delete (espelhamento estrito)
DRY_RUN = False                      # True simula o backup sem alterar arquivos
ARQUIVO_LOG = "/var/log/backup_generico.log"  # Use caminho em /home se não rodar como root
OPCOES_RSYNC_EXTRA = [
    "--exclude=.cache/",
    "--exclude=__pycache__/",
]

# ==============================================================================
# LÓGICA DO SCRIPT
# ==============================================================================


def configurar_logging(caminho_log: str) -> logging.Logger:
    logger = logging.getLogger("backup_generico")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    try:
        log_path = Path(caminho_log)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as exc:
        logger.warning("Não foi possível gravar log em '%s': %s", caminho_log, exc)

    return logger


def montar_comando_rsync(logger: logging.Logger) -> list[str]:
    if shutil.which("rsync") is None:
        raise RuntimeError("O binário 'rsync' não foi encontrado no sistema.")

    origem_path = Path(ORIGEM)
    if not origem_path.exists():
        raise FileNotFoundError(f"Caminho de origem não existe: {ORIGEM}")

    # Garante barra final para copiar o conteúdo do diretório de origem
    origem_str = str(origem_path)
    if not origem_str.endswith("/"):
        origem_str += "/"

    sufixo_data = f"/{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}" if CRIAR_SUBPASTA_DATA else ""

    cmd = ["rsync", "-avh", "--stats"]

    if EXCLUIR_REMOVIDOS_NO_DESTINO:
        cmd.append("--delete")

    if DRY_RUN:
        cmd.append("--dry-run")

    cmd.extend(OPCOES_RSYNC_EXTRA)

    modo = MODO_BACKUP.strip().lower()
    if modo == "local":
        destino_final = f"{DESTINO_LOCAL.rstrip('/')}{sufixo_data}"
        Path(destino_final).mkdir(parents=True, exist_ok=True)
        cmd.extend([origem_str, destino_final])
    elif modo == "ssh":
        if not SSH_USUARIO or not SSH_HOST or not DESTINO_REMOTO:
            raise ValueError("Preencha SSH_USUARIO, SSH_HOST e DESTINO_REMOTO no modo 'ssh'.")

        ssh_parts = ["ssh", "-p", str(SSH_PORTA), "-o", "BatchMode=yes"]
        if SSH_CHAVE_PRIVADA:
            ssh_parts.extend(["-i", SSH_CHAVE_PRIVADA])

        cmd.extend(["-e", " ".join(ssh_parts)])
        destino_final = f"{SSH_USUARIO}@{SSH_HOST}:{DESTINO_REMOTO.rstrip('/')}{sufixo_data}"
        cmd.extend([origem_str, destino_final])
    else:
        raise ValueError(f"MODO_BACKUP inválido: '{MODO_BACKUP}'. Use 'local' ou 'ssh'.")

    logger.debug("Comando montado: %s", " ".join(cmd))
    return cmd


def executar_backup() -> int:
    logger = configurar_logging(ARQUIVO_LOG)
    logger.info("Iniciando backup | Modo: %s | Origem: %s", MODO_BACKUP, ORIGEM)

    try:
        comando = montar_comando_rsync(logger)
        processo = subprocess.run(
            comando,
            text=True,
            capture_output=True,
            check=False,
        )

        if processo.stdout:
            for linha in processo.stdout.strip().splitlines():
                logger.info(linha)

        if processo.returncode != 0:
            logger.error("Falha no rsync (código %d): %s", processo.returncode, processo.stderr.strip())
            return processo.returncode

        logger.info("Backup concluído com sucesso.")
        return 0

    except Exception as exc:
        logger.exception("Erro durante a execução do backup: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(executar_backup())
