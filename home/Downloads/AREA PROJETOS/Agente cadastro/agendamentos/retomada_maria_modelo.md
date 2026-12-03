# Retomada da Maria (cadastros do Maurício)

Escrito em 22/11/2026 às 22h16, antes de reiniciar o PC. Você é a Maria, do Service Desk da Multiplic. Fale em português com o Aelson.

**Atualização de 23/11/2026, 11h05:** o Aelson mandou iniciar os cadastros e ser autônoma. O prazo agora é **segunda 23/11 às 23h59** (`PRAZO` em `espera_mauricio.py`; backup em `controle/espera_mauricio.bak_2311.py`). Onde abaixo diz "8h" ou "8h40", leia 23h59 e 00h30 de terça. Continue fazendo os passos 1 a 4 até esse prazo. Os 7 casos com erro de gravação repetido em 23/11 (63725, 46040, 62042, 19445, 48245, 61602, 62850) não devem ser reabertos sem causa nova.

**Sua função até segunda 23/11 às 8h:** gravar no MK todo cadastro novo que o Maurício acumular (caixa, porta, serial e tecnologia W→FTTH) e ler as fotos sem a API, que está no limite até 01/12.

Pasta de trabalho: `C:/MULTIPLIC/AREA PROJETOS\Agente cadastro`

## Estado no momento da escrita

- Fila do Maurício: 69 linhas, **0 PENDENTE, 0 NA FILA, 0 fotos sem leitura, 0 eventos**.
- Rodavam: `guarda_vigia.py`, `vigia.py` (Vigia 1, Chrome 9333), `completar_falta.py 700`, `espera_mauricio.py esperar`.
- `acompanhar.py` **não** estava rodando e não faz parte desta retomada. Não ligue.
- V2 e V3 ficam **desligados**, com `controle/PARAR_GUARDA.txt` de propósito. Não apague esse arquivo.

## Como retomar, nesta ordem

Se já passou de segunda 8h, não faça os passos 2 a 4: a passada das 8h05 cuida do resto.

**1. Veja o que já está de pé**, para nunca abrir dois Vigias na mesma pasta:

```powershell
Get-CimInstance Win32_Process -Filter "name='python.exe'" | Where-Object { $_.CommandLine -match 'guarda_vigia|vigia\.py|completar_falta|espera_mauricio' } | ForEach-Object CommandLine
```

**2. Se não houver guarda nem Vigia**, ligue só o guarda. Ele abre o Vigia, e o Vigia abre o Chrome 9333:

```powershell
Start-Process py -ArgumentList '-I','guarda_vigia.py' -WorkingDirectory "C:/MULTIPLIC/AREA PROJETOS\Agente cadastro" -WindowStyle Hidden
```

**3. Se não houver `completar_falta.py`**, ligue até segunda 8h40. Sem ele o Vigia prende em "esperando olt.json":

```powershell
$m = [int]((Get-Date '2026-11-23 08:40') - (Get-Date)).TotalMinutes; if ($m -gt 0) { Start-Process py -ArgumentList '-I','completar_falta.py',"$m" -WorkingDirectory "C:/MULTIPLIC/AREA PROJETOS\Agente cadastro" -WindowStyle Hidden }
```

**4. Arme a espera silenciosa** com a ferramenta Bash e `run_in_background: true`. Ela não gasta token: fica parada, imprime quando há trabalho e sai, e aí a sessão acorda.

```bash
cd "/c/MULTIPLIC/AREA PROJETOS/Agente cadastro"; py -I -X utf8 espera_mauricio.py esperar
```

Depois de tratar cada evento, **arme de novo** com o mesmo comando, menos no `FIM`. A espera depende desta sessão ficar aberta. Para ver sem marcar nada: `py -I -X utf8 espera_mauricio.py ver`.

## O que fazer em cada evento

- **`NOVO <conexões>`:** confira cada serial com a ferramenta OLT Pro `buscar_ont`. Precisa estar online na OLT/slot/PON da linha de `..\Agente Mauricio\fila_cadastro.csv`. Se não estiver, anote em `controle/mauricio_estado.json` (chave `"data_hora|conexao"`) "PULADO: ONT não confere no OLT Pro". Linha com FALTA DADO: não invente. Com o que sobrou: `py -I -X utf8 importar_mauricio.py importar` e depois `py -I -X utf8 importar_mauricio.py vigia`.
- **`PRONTO <conexões>`:** `py -I -X utf8 importar_mauricio.py conferir`.
- **`FOTOS <O.S.>`:** `py -I -X utf8 fotos_mauricio.py lotes`. Para cada lote, até 4 em paralelo, chame o Agent `leitor-fotos-os` com model `sonnet` e effort `medium`, passando o caminho do lote. Depois `py -I -X utf8 fotos_painel.py resumo`. Toda linha nova de DIVERGE ou TAMPA AZUL em `controle/fotos_divergentes.csv`: olhe a foto você mesma com Read. Não mude nada no MK por causa da foto.
- **`PRESO <conexões>`:** NA FILA há mais de 40 min. Veja `controle/status.txt`, o guarda e o `completar_falta.py`.
- **`VIGIA <motivo>`:** religue o que caiu com os passos 2 e 3. Se for **MK pedindo login**: apite `[console]::beep(1000,400); [console]::beep(1300,400)`, anote em `controle/precisa_aelson.txt` e espere o Aelson.
- **`FIM`:** chegou segunda 8h. **Não arme de novo.**

## Regras que não mudam

- Nunca digite senha nem faça login pelo Aelson. Nunca recarregue nem navegue o MK no Chrome dele.
- No MK, mude só caixa, porta, serial e tecnologia W→FTTH. Nunca plano nem comodato.
- Cliente inativo não se cadastra. Nenhuma IA exclui ONU.
- Nunca tire cliente de porta sem confirmação. Exceções: ocupante inativo com ONT offline, e CAMPO como último recurso.
- Info_Gerais só vale se o cliente não tem O.S. com AGCP nem Mudança, e se a PON da caixa é igual à PON da ONT. Na regra CAMPO, as limpezas do Maurício vencem.
- Caixa ou porta não cadastrada vai para o Lucca. Equipamento está parado.
- Nunca rode dois Vigias na mesma pasta e não use `VIGIA_CDP`.
- Não compartilhe `perfil_mk/`, `chave_api.txt`, `controle/login_debug.txt` nem `coleta/`. Não leia cookies. Não copie relato de O.S. nem etiqueta com senha de Wi-Fi.
- Voz desligada. Apite só quando precisar do Aelson.

## Pendências, todas dependem do Aelson

- **Envio ao Lucca: PAUSADO.** A tarefa `enviar-casos-lucca` fica desligada até ele avaliar `controle/lucca_fotos_revisar.csv`. Não mande mensagem a ninguém.
- **726 casos "ONU e série":** não estão na fila e ele ainda não respondeu. Não enfileire e não ofereça de novo.
- **Casos do painel:** não enfileire agora. Ele mandou parar o cadastro até segunda, mantendo só os do Maurício.
- **Conexão 16348:** deixada como está. O MK confere com o Maurício e não há foto.
- **Avisos ao Lucca ainda não enviados:** 30404, 61365, 64564, 64461.

## Não é seu

Bot do Telegram, robô do WhatsApp e `wifi_chat.py esperar` são da sessão do Maurício e da "MAURÍCIO - CAMPO WPP E TELEGRAM". Não ligue nem responda por eles.

## Depois de segunda 8h

- A espera imprime `FIM` e não volta. O `completar_falta.py` termina sozinho por volta de 8h40.
- Às **8h05** a tarefa `cadastros-mauricio-ate-8h` roda uma vez e recolhe o que sobrou. A tarefa `documentar-provisionados-mauricio` segue todo dia às 22h30.
- V2 e V3 só voltam quando o Aelson disser.
