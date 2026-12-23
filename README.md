
#linux-server-maintenance

## Boas práticas
Um script por tarefa: fica mais fácil testar e descobrir falhas.

Configuração separada: caminhos, limites e serviços ficam em um arquivo de configuração, não espalhados pelo código.
Logs: grave data, tarefa e resultado. Evite guardar senhas ou chaves nos logs.
Permissões: scripts administrativos devem ser editáveis apenas por administradores e executados com os privilégios necessários — não rode tudo como root sem necessidade.
Agendamento: use systemd timers ou cron. Em servidores, timers do systemd costumam facilitar o controle de execução e logs.

TODO:

- [x] Backup (em teste)  
- [ ] Restore  
- [ ] Testes  
- [ ] Funções específicas do server  
- [ ] Monitoramento  
- [ ] Atualizações de segurança  
- [x] Gestão de logs (em teste)  
 

## Backups Arquivos Comuns:

 - [x] criar cópia 
 - [ ] verificar se foram gerados arquivos
 - [ ] testar restaurações
  
```bash
#!/usr/bin/env bash
set -Eeuo pipefail
#Nome arquivo: backup_etc.sh
#Exemplo: executar um backup todo dia às 2h:
0 2 * * * /usr/local/bin/backup_etc.sh

# ==============================================================================
# CABEÇALHO PADRÃO E VARIÁVEIS DE AMBIENTE
# ==============================================================================
SISTEMA="portais"
LOCAL="$(hostname -s)"
DATA_HORA="$(date +%Y%m%d-%H%M)"
PREFIXO_ARQUIVO="${SISTEMA}_${LOCAL}_${DATA_HORA}"

BACKUP_DIR="/backup_aws"
ARQUIVO_LOG="${BACKUP_DIR}/backup_${PREFIXO_ARQUIVO}.log"
EMAIL_ALERTA="br.infra.domain.sc@domain.com.br"

mkdir -p "$BACKUP_DIR"

# ==============================================================================
# TRATAMENTO DE ERROS
# ==============================================================================
notificar_erro() {
    local linha=$1
    local mensagem="Erro na linha ${linha} durante o backup de ${SISTEMA} em ${LOCAL} (${DATA_HORA})."
    echo "$mensagem" >> "$ARQUIVO_LOG"
    echo "$mensagem" | mail -s "ERRO: Backup ${SISTEMA} - ${LOCAL}" "$EMAIL_ALERTA"
}
trap 'notificar_erro $LINENO' ERR

# ==============================================================================
# EXECUÇÃO DO BACKUP
# ==============================================================================
echo "[$(date +%H:%M:%S)] Iniciando backup de ${SISTEMA} em ${LOCAL}..." | tee -a "$ARQUIVO_LOG"

# Gera arquivos no padrão: portais_servidor_20261223-1420_etc.tar.gz
tar -zcf "${BACKUP_DIR}/${PREFIXO_ARQUIVO}_etc.tar.gz" -C /etc . >> "$ARQUIVO_LOG" 2>&1
tar -zcf "${BACKUP_DIR}/${PREFIXO_ARQUIVO}_www.tar.gz" -C /var/www . >> "$ARQUIVO_LOG" 2>&1

# Ajuste de permissões
chown -R root:ec2-user "$BACKUP_DIR"
chmod -R 770 "$BACKUP_DIR"

echo "[$(date +%H:%M:%S)] Backup finalizado com sucesso!" | tee -a "$ARQUIVO_LOG"
``` 


## Funções específicas do server.
 - Verificação de serviços: conferir se serviços essenciais estão ativos e reiniciá-los apenas com regras claras.
 - Segurança: revisar permissões, contas, acessos SSH e alertas.
 - Relatórios e alertas: registrar o resultado e avisar alguém quando houver falha.
common.sh


## Monitoramento: espaço em disco, memória, carga, serviços e logs.
check-disk.sh



## Atualizações de segurança
update-system.sh

## Gestão de logs - Limpeza: remover arquivos temporários e logs antigos conforme a política definida. 
logs.sh

```bash
#!/usr/bin/env bash
set -Eeuo pipefail

# ==============================================================================
# CABEÇALHO PADRÃO E VARIÁVEIS DE AMBIENTE
# ==============================================================================
SISTEMA="portais"
LOCAL="$(hostname -s)"
DATA_HORA="$(date +%Y%m%d-%H%M)"

PASTAS_SITE="/var/www/html"
DIAS_RETENCAO=30
LOG_DIR="/var/log/scripts"
ARQUIVO_LOG="${LOG_DIR}/limpeza_${SISTEMA}_${LOCAL}_${DATA_HORA}.log"
EMAIL_ALERTA="br.infra.domain.sc@domain.com.br"

mkdir -p "$LOG_DIR"

# ==============================================================================
# TRATAMENTO DE ERROS
# ==============================================================================
notificar_erro() {
    local linha=$1
    local mensagem="Erro na linha ${linha} durante a limpeza de logs de ${SISTEMA} em ${LOCAL} (${DATA_HORA})."
    echo "$mensagem" >> "$ARQUIVO_LOG"
    echo "$mensagem" | mail -s "ERRO: Limpeza de Logs ${SISTEMA} - ${LOCAL}" "$EMAIL_ALERTA"
}
trap 'notificar_erro $LINENO' ERR

# ==============================================================================
# EXECUÇÃO DA LIMPEZA
# ==============================================================================
echo "[$(date +%H:%M:%S)] Iniciando limpeza de logs em ${LOCAL}..." | tee -a "$ARQUIVO_LOG"

for PASTA in "$PASTAS_SITE"/*; do
    if [ -d "${PASTA}/storage/log" ]; then
        echo "Limpando logs de: $(basename "$PASTA")" | tee -a "$ARQUIVO_LOG"
        find "${PASTA}/storage/log" -maxdepth 1 -name "*.txt" -type f -mtime +"$DIAS_RETENCAO" -delete
    fi
done

echo "[$(date +%H:%M:%S)] Limpeza concluída com sucesso." | tee -a "$ARQUIVO_LOG"
``` 






