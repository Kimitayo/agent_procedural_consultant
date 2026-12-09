# Consultor Processual

A partir de trechos de um documento processual, o agente organiza os fatos em ordem cronológica e associa cada evento à página e ao trecho que o sustentam. A cronologia pode apoiar a análise FIRAC+ e a preparação da narrativa fática de uma minuta de denúncia.

## Como funciona

O agente recebe um arquivo JSON com os chunks de um único documento. Uma ferramenta recompõe as páginas, a skill orienta a geração da cronologia e o validador confere a saída. O código verifica o identificador do documento, a ordem das datas e a presença das citações nas páginas indicadas. Uma chamada separada ao modelo aplica a rubrica de qualidade.

```mermaid
flowchart TD
    A["JSON de chunks"] --> B["Recompor páginas"]
    B --> C["Gerar cronologia com a skill"]
    C --> D["Validar referências e aplicar a rubrica"]
    D --> E{"Parecer aprovado?"}
    E -->|Sim| F["Revisão humana"]
    E -->|Não| G{"Há tentativa disponível?"}
    G -->|Revisar com o parecer| C
    G -->|Limite atingido| H["Reprovada"]
```

O fluxo permite até **duas tentativas**. A segunda recebe o parecer e a versão anterior, quando disponível. `REVISAO_HUMANA` indica aprovação na validação automática e encaminhamento para conferência humana. `REPROVADA` indica que a última tentativa atingiu o limite com problemas.

## Instalação local

Na raiz do projeto, use **Python 3.12**. Os comandos abaixo são para PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Crie um arquivo `.env` na raiz e preencha a chave do Gemini. `CHAT_MODEL` é opcional e o exemplo usa o modelo padrão do projeto. Mantenha a chave no seu ambiente local.

```dotenv
GOOGLE_API_KEY=SUA_CHAVE
CHAT_MODEL=google_genai:gemini-3.1-flash-lite
```

## Formato da entrada

Use um JSON com uma lista de chunks. Cada chunk contém o ID do documento, a página, a sequência dentro da página e o texto. O mesmo ID identifica todos os chunks da entrada.

Exemplo sintético para salvar como `dados/chunks-exemplo.json`.

```json
[
  {
    "conteudo_extraido_id": "demo-001",
    "pagina": 1,
    "chunk_sequencia_na_pagina": 1,
    "texto_md": "Em 04/12/2026, foi juntado o relatório de vistoria ao procedimento."
  }
]
```

Use material sintético, anonimizado ou expressamente autorizado para o ambiente da demonstração. A geração e a avaliação enviam o texto ao provedor de modelo configurado.

## Executar pelo terminal

```powershell
python -m scripts.rodar_cronologia .\dados\chunks-exemplo.json
```

Cada evento da cronologia apresenta a data em `DD-MM-AAAA`, o fato, o ID do documento, a página e o trecho de evidência. A saída também inclui as pendências, o status, o número de tentativas, o parecer final e o histórico de avaliações.

## Executar pelo Streamlit

```powershell
python -m streamlit run .\interface\app.py
```

Abra o endereço exibido no terminal, envie o JSON e selecione **Gerar cronologia**. Você pode abrir a evidência de cada evento, acompanhar o histórico das rubricas e baixar o resultado em JSON.

## Testes

```powershell
python -m unittest discover -s tests -v
```

Os testes usam respostas simuladas do gerador e do avaliador. A suíte cobre os cinco cenários do seminário e o encerramento após duas tentativas reprovadas.

| Cenário | Comportamento esperado |
| --- | --- |
| Resposta correta | Encaminha a cronologia para revisão humana. |
| Fato inventado | Recebe o parecer de fidelidade à fonte e tenta corrigir. |
| Evento omitido | Recebe o parecer de completude e tenta corrigir. |
| Página inválida | A verificação local aponta a referência e solicita correção. |
| Campo obrigatório ausente | O schema identifica o campo e o grafo solicita correção. |

## Deploy no Streamlit Community Cloud

Na criação do app, selecione o repositório do projeto, a branch de publicação e `interface/app.py` como **Main file path**. Em **Advanced settings**, selecione **Python 3.12** e configure a chave real em **Secrets** no formato TOML.

```toml
GOOGLE_API_KEY = "SUA_CHAVE"
CHAT_MODEL = "google_genai:gemini-3.1-flash-lite"
```

Salve e selecione **Deploy**. O Community Cloud fornece o link `streamlit.app`. [Guia de deploy](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Configuração de secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

## Arquivos principais

| Arquivo | Função |
| --- | --- |
| [agente/graph.py](agente/graph.py) | Coordena a montagem, a geração, a validação e a revisão. |
| [agente/executor.py](agente/executor.py) | Carrega a skill e gera ou revisa a cronologia. |
| [agente/schemas.py](agente/schemas.py) | Define os contratos de entrada e saída. |
| [agente/modelo.py](agente/modelo.py) | Configura o modelo e lê as credenciais do ambiente. |
| [skills/cronologia-processual/SKILL.md](skills/cronologia-processual/SKILL.md) | Orienta a extração de eventos, evidências e pendências. |
| [tools/fonte_chunks.py](tools/fonte_chunks.py) | Ordena os chunks e recompõe as páginas. |
| [tools/validador.py](tools/validador.py) | Confere as referências e aplica a rubrica. |
| [rubricas/cronologia.md](rubricas/cronologia.md) | Define os critérios de avaliação. |
| [interface/app.py](interface/app.py) | Exibe a cronologia, as evidências e o parecer no Streamlit. |
| [tests/test_cronologia.py](tests/test_cronologia.py) | Testa aprovações, reprovações e revisões com respostas simuladas. |
