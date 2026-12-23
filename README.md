
#linux-server-maintenance

## Boas práticas
Um script por tarefa: fica mais fácil testar e descobrir falhas.

Configuração separada: caminhos, limites e serviços ficam em um arquivo de configuração, não espalhados pelo código.
Logs: grave data, tarefa e resultado. Evite guardar senhas ou chaves nos logs.
Permissões: scripts administrativos devem ser editáveis apenas por administradores e executados com os privilégios necessários — não rode tudo como root sem necessidade.
Agendamento: use systemd timers ou cron. Em servidores, timers do systemd costumam facilitar o controle de execução e logs.

TODO:

- [x] Backup (em teste)  
- [x] Restore e Teste de Restore (em teste) 
- [x] Script de Relatório de Mudanças (em teste)
- [x] Limpeza da pasta de teste de restore.  (em teste)
- [ ] Funções específicas do server  
- [ ] Monitoramento  
- [ ] Atualizações de segurança  
- [x] Gestão de logs (em teste)  
 

## Backups Arquivos Comuns:

 - [x] criar cópia 
 - [x] verificar se foram gerados arquivos
 - [x] testar restaurações
  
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

## Script de Restore e Teste de Restore
```bash
#!/usr/bin/env bash
set -Eeuo pipefail
#====================================================
# INSTRUÇÕES DE USO - RESTAURAÇÃO OU TESTE PERIÓDICO
#====================================================
# 1 - Permissão de execução: chmod +x restore_teste_etc.sh
# 2 - Testar automaticamente o backup mais recente: sudo ./restore_teste_etc.sh
# 3 - Testar/restaurar um arquivo específico: sudo ./restore_teste_etc.sh /backup_aws/portais_servidor_20261223-1420_etc.tar.gz

# ==============================================================================
# CABEÇALHO PADRÃO E VARIÁVEIS DE AMBIENTE
# ==============================================================================
SISTEMA="portais"
LOCAL="$(hostname -s)"
DATA_HORA="$(date +%Y%m%d-%H%M)"

BACKUP_DIR="/backup_aws"
# Se nenhum arquivo for passado por parâmetro, pega o backup do _etc mais recente
ARQUIVO_BACKUP="${1:-$(ls -1t "${BACKUP_DIR}"/*_etc.tar.gz 2>/dev/null | head -n 1 || true)}"

DESTINO_RESTORE="/tmp/restore_etc_${LOCAL}_${DATA_HORA}"
ARQUIVO_LOG="${BACKUP_DIR}/restore_teste_${SISTEMA}_${LOCAL}_${DATA_HORA}.log"
EMAIL_ALERTA="br.infra.domain.sc@domain.com.br"

# ==============================================================================
# TRATAMENTO DE ERROS
# ==============================================================================
notificar_erro() {
    local linha=$1
    local mensagem="Erro na linha ${linha} durante o teste/restore do /etc em ${LOCAL} (${DATA_HORA})."
    echo "$mensagem" | tee -a "$ARQUIVO_LOG"
    echo "$mensagem" | mail -s "ERRO: Teste/Restore /etc ${SISTEMA} - ${LOCAL}" "$EMAIL_ALERTA"
}
trap 'notificar_erro $LINENO' ERR

# ==============================================================================
# VALIDAÇÕES INICIAIS
# ==============================================================================
if [[ -z "$ARQUIVO_BACKUP" || ! -f "$ARQUIVO_BACKUP" ]]; then
    echo "ERRO: Nenhum arquivo de backup encontrado em ${BACKUP_DIR}." | tee -a "$ARQUIVO_LOG"
    exit 1
fi

echo "[$(date +%H:%M:%S)] Iniciando teste/restore do arquivo: ${ARQUIVO_BACKUP}" | tee -a "$ARQUIVO_LOG"

# ==============================================================================
# ETAPA 1: TESTE DE INTEGRIDADE DO ARQUIVO COMPACTADO
# ==============================================================================
echo "[$(date +%H:%M:%S)] 1/3 - Testando integridade do .tar.gz..." | tee -a "$ARQUIVO_LOG"
tar -tzf "$ARQUIVO_BACKUP" > /dev/null
echo "[$(date +%H:%M:%S)] Integridade OK! O arquivo não está corrompido." | tee -a "$ARQUIVO_LOG"

# ==============================================================================
# ETAPA 2: EXTRAÇÃO SEGURA (ISOLADA)
# ==============================================================================
echo "[$(date +%H:%M:%S)] 2/3 - Extraindo arquivos para pasta isolada: ${DESTINO_RESTORE}" | tee -a "$ARQUIVO_LOG"
mkdir -p "$DESTINO_RESTORE"
tar -xzpf "$ARQUIVO_BACKUP" -C "$DESTINO_RESTORE" >> "$ARQUIVO_LOG" 2>&1

# ==============================================================================
# ETAPA 3: AUDITORIA E COMPARAÇÃO BÁSICA
# ==============================================================================
QTD_ARQUIVOS=$(find "$DESTINO_RESTORE" -type f | wc -l)
TAMANHO_TOTAL=$(du -sh "$DESTINO_RESTORE" | cut -f1)

echo "[$(date +%H:%M:%S)] 3/3 - Teste concluído com sucesso!" | tee -a "$ARQUIVO_LOG"
echo " -> Arquivos restaurados: ${QTD_ARQUIVOS}" | tee -a "$ARQUIVO_LOG"
echo " -> Tamanho extraído:     ${TAMANHO_TOTAL}" | tee -a "$ARQUIVO_LOG"
echo " -> Caminho para revisão: ${DESTINO_RESTORE}" | tee -a "$ARQUIVO_LOG"

```

## Script de Relatório de Mudanças (relatorio_diff_etc.sh)
Compara a pasta extraída pelo restore (/tmp/restore_etc_...) com o /etc atual em produção, gerando um relatório claro do que foi alterado, adicionado ou removido.
```bash
#!/usr/bin/env bash
set -Eeuo pipefail
# Permissão de execução: chmod +x relatorio_diff_etc.sh



# ==============================================================================
# CABEÇALHO PADRÃO E VARIÁVEIS DE AMBIENTE
# ==============================================================================
SISTEMA="portais"
LOCAL="$(hostname -s)"
DATA_HORA="$(date +%Y%m%d-%H%M)"

# Se não passar o caminho como argumento, pega a pasta de restore mais recente em /tmp
PASTA_RESTORE="${1:-$(ls -1dt /tmp/restore_etc_* 2>/dev/null | head -n 1 || true)}"
DIR_PRODUCAO="/etc"

RELATORIO_DIR="/var/log/scripts"
ARQUIVO_RELATORIO="${RELATORIO_DIR}/diff_etc_${SISTEMA}_${LOCAL}_${DATA_HORA}.txt"
EMAIL_ALERTA="br.infra.domain.sc@domain.com.br"

mkdir -p "$RELATORIO_DIR"

# ==============================================================================
# TRATAMENTO DE ERROS
# ==============================================================================
notificar_erro() {
    local linha=$1
    local mensagem="Erro na linha ${linha} ao gerar relatório de diff do /etc em ${LOCAL} (${DATA_HORA})."
    echo "$mensagem" | mail -s "ERRO: Relatório Diff /etc ${SISTEMA} - ${LOCAL}" "$EMAIL_ALERTA"
}
trap 'notificar_erro $LINENO' ERR

# ==============================================================================
# VALIDAÇÕES INICIAIS
# ==============================================================================
if [[ -z "$PASTA_RESTORE" || ! -d "$PASTA_RESTORE" ]]; then
    echo "ERRO: Nenhuma pasta de restore encontrada em /tmp/restore_etc_*."
    exit 1
fi

# ==============================================================================
# GERAÇÃO DO RELATÓRIO DE MUDANÇAS
# ==============================================================================
{
    echo "=============================================================================="
    echo "RELATÓRIO DE MUDANÇAS (/etc PRODUÇÃO vs BACKUP RESTAURADO)"
    echo "Sistema:  ${SISTEMA}"
    echo "Servidor: ${LOCAL}"
    echo "Data:     ${DATA_HORA}"
    echo "Backup:   ${PASTA_RESTORE}"
    echo "=============================================================================="
    echo ""

    # O comando diff retorna 1 quando encontra diferenças. O "|| true" impede que o "set -e" aborte o script.
    diff -rq --no-dereference "$PASTA_RESTORE" "$DIR_PRODUCAO" || true

    echo ""
    echo "=============================================================================="
    echo "FIM DO RELATÓRIO"
    echo "=============================================================================="
} > "$ARQUIVO_RELATORIO"

echo "[$(date +%H:%M:%S)] Relatório gerado em: ${ARQUIVO_RELATORIO}"
```
## Script de Limpeza de Restore (limpa_restore_etc.sh)
Remove as pastas temporárias de teste de restore em /tmp (por padrão, mantém apenas as que foram criadas nas últimas 24 horas ou apaga tudo se configurado para 0).

```bash
#!/usr/bin/env bash
set -Eeuo pipefail

# Permissão de execução: chmod +x limpa_restore_etc.sh


# ==============================================================================
# CABEÇALHO PADRÃO E VARIÁVEIS DE AMBIENTE
# ==============================================================================
SISTEMA="portais"
LOCAL="$(hostname -s)"
DATA_HORA="$(date +%Y%m%d-%H%M)"

PREFIXO_TMP="/tmp/restore_etc_"
DIAS_RETENCAO=1   # Use 0 para apagar TODAS as pastas de restore imediatamente
LOG_DIR="/var/log/scripts"
ARQUIVO_LOG="${LOG_DIR}/limpeza_restore_${SISTEMA}_${LOCAL}.log"

mkdir -p "$LOG_DIR"

# ==============================================================================
# EXECUÇÃO DA LIMPEZA
# ==============================================================================
echo "[$(date +%Y-%m-%d_%H:%M:%S)] Iniciando limpeza de pastas temporárias de restore..." >> "$ARQUIVO_LOG"

if [[ "$DIAS_RETENCAO" -eq 0 ]]; then
    find /tmp -maxdepth 1 -type d -name "restore_etc_*" -exec rm -rf {} +
else
    find /tmp -maxdepth 1 -type d -name "restore_etc_*" -mtime +"$DIAS_RETENCAO" -exec rm -rf {} +
fi

echo "[$(date +%Y-%m-%d_%H:%M:%S)] Limpeza concluída." >> "$ARQUIVO_LOG"
```
## Crontab
```bash
# 03:00 - Extrai o backup mais recente do /etc em /tmp
0 3 * * 0 /caminho/scripts/restore_teste_etc.sh

# 03:15 - Compara o /tmp extraído com o /etc atual e salva o relatório
15 3 * * 0 /caminho/scripts/relatorio_diff_etc.sh

# 04:00 - Limpa pastas de restore antigas para liberar espaço em /tmp
0 4 * * 0 /caminho/scripts/limpa_restore_etc.sh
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






