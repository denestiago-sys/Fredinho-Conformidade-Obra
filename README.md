# Conformidade Documental de Obra — FNSP

App Streamlit que analisa se a documentação anexada a um plano de aplicação
de obra (construção, reforma ou ampliação) atende às exigências de:

- Portaria MJSP nº 737/2024, Art. 10
- Lei nº 14.133/2021, Art. 6º, incisos XVIII e XXV

## Como colocar no ar (Streamlit Cloud)

1. Crie um repositório novo no GitHub e suba estes 3 arquivos
   (`app.py`, `requirements.txt`, `README.md`).
2. Em [share.streamlit.io](https://share.streamlit.io), clique em
   **New app** e aponte para esse repositório (branch `main`, arquivo
   principal `app.py`).
3. Antes de rodar pela primeira vez (ou depois, em **Settings → Secrets**),
   adicione sua chave de API da Anthropic no formato:

   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```

   Essa chave é criada em [console.anthropic.com](https://console.anthropic.com)
   → **API Keys**. Ela fica guardada como segredo do app — ninguém que usar
   o link consegue vê-la.
4. Pronto. Compartilhe o link do app com quem for usar (de qualquer
   estado) — cada análise consome créditos da sua conta de API.

## Sobre custos

Cada análise faz uma chamada à API da Claude com o texto extraído dos PDFs
enviados (limitado a ~150.000 caracteres no total, para manter o custo e o
tempo de resposta previsíveis). Documentos muito grandes são resumidos
proporcionalmente antes do envio — o app avisa quando isso acontece.

## Limitações conhecidas

- PDFs escaneados sem camada de texto (imagem pura) não têm o conteúdo
  extraído; o app avisa quais arquivos ficaram "sem texto". Nesses casos,
  a informação daquele documento não entra na análise.
- A extração de proprietário depende do que está escrito no documento —
  o app nunca inventa um nome; se não achar, diz isso explicitamente.
