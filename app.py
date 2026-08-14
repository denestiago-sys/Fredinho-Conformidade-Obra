import re
from pathlib import Path

import anthropic
import pdfplumber
import streamlit as st

# ---------------------------------------------------------------------------
# Configuração da página
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Conformidade Documental de Obra — FNSP",
    page_icon="📐",
    layout="centered",
)

st.markdown(
    """
    <style>
    .header-title { font-size: 1.6rem !important; font-weight: 700; margin: 0; line-height: 1.2; }
    .app-subtitle { margin: 4px 0 20px 0; color: #5B6B78; font-size: 0.95rem; }
    .lawbox {
        background: #F6F2E7; border: 1px solid #E4DCC8; border-radius: 6px;
        padding: 14px 18px; font-size: 0.82rem; color: #33404a; margin-bottom: 18px;
    }
    .lawbox b { color: #153756; }
    .verdict-badge {
        display:inline-block; font-weight:700; font-size:0.85rem; letter-spacing:.03em;
        padding: 6px 14px; border-radius: 4px; border: 1.5px solid currentColor; margin-bottom: 10px;
    }
    .verdict-conforme { background:#E4EFE7; color:#2F6F4E; }
    .verdict-parcial  { background:#F5ECD8; color:#9C6B12; }
    .verdict-nao      { background:#F5E4E1; color:#B23A2E; }
    div[data-testid="stFileUploaderDropzone"] { border-radius: 6px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<p class="header-title">Conformidade Documental de Obra — FNSP</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="app-subtitle">Confere se a documentação anexada a um plano de aplicação (obra) '
    'atende às exigências legais para financiamento de construção, reforma ou ampliação.</p>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="lawbox">
    <b>Base legal aplicada</b><br>
    · Portaria MJSP nº 737/2024, Art. 10 — exige projeto básico e documento de titularidade dominial<br>
    · Lei nº 14.133/2021, Art. 6º, incisos XVIII e XXV — definem o que é projeto básico e seus elementos obrigatórios
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Base legal (prompt de sistema)
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """Você é um analista técnico responsável por conferir, de forma prévia e informativa, se a documentação de um plano de aplicação de recursos do FNSP destinada a financiamento de OBRA (construção, reforma ou ampliação) está de acordo com as seguintes normas. O ente federativo (estado) pode variar — analise sempre com base nos documentos efetivamente enviados, nunca assuma dados de um caso anterior.

### BASE LEGAL 1 — Portaria MJSP nº 737/2024, Art. 10
"Para o financiamento de construção, de reforma e de ampliação, é necessária a comprovação, anexa ao plano de aplicação, dos seguintes requisitos:
I – projeto básico; e
II – documentos de titularidade dominial da área de intervenção."

### BASE LEGAL 2 — Lei nº 14.133/2021, Art. 6º
XVIII - serviços técnicos especializados de natureza predominantemente intelectual: aqueles realizados em trabalhos relativos a:
a) estudos técnicos, planejamentos, projetos básicos e projetos executivos;
b) pareceres, perícias e avaliações em geral;
c) assessorias e consultorias técnicas e auditorias financeiras e tributárias;
d) fiscalização, supervisão e gerenciamento de obras e serviços;
e) patrocínio ou defesa de causas judiciais e administrativas;
f) treinamento e aperfeiçoamento de pessoal;
g) restauração de obras de arte e de bens de valor histórico;
h) controles de qualidade e tecnológico, análises, testes e ensaios de campo e laboratoriais, instrumentação e monitoramento de parâmetros específicos de obras e do meio ambiente e demais serviços de engenharia que se enquadrem na definição deste inciso.

XXV - projeto básico: conjunto de elementos necessários e suficientes, com nível de precisão adequado para definir e dimensionar a obra ou o serviço, ou o complexo de obras ou de serviços objeto da licitação, elaborado com base nas indicações dos estudos técnicos preliminares, que assegure a viabilidade técnica e o adequado tratamento do impacto ambiental do empreendimento e que possibilite a avaliação do custo da obra e a definição dos métodos e do prazo de execução, devendo conter os seguintes elementos:
a) levantamentos topográficos e cadastrais, sondagens e ensaios geotécnicos, ensaios e análises laboratoriais, estudos socioambientais e demais dados e levantamentos necessários para execução da solução escolhida;
b) soluções técnicas globais e localizadas, suficientemente detalhadas, de forma a evitar, por ocasião da elaboração do projeto executivo e da realização das obras e montagem, a necessidade de reformulações ou variantes quanto à qualidade, ao preço e ao prazo inicialmente definidos;
c) identificação dos tipos de serviços a executar e dos materiais e equipamentos a incorporar à obra, bem como das suas especificações, de modo a assegurar os melhores resultados para o empreendimento e a segurança executiva na utilização do objeto, para os fins a que se destina, considerados os riscos e os perigos identificáveis, sem frustrar o caráter competitivo para a sua execução;
d) informações que possibilitem o estudo e a definição de métodos construtivos, de instalações provisórias e de condições organizacionais para a obra, sem frustrar o caráter competitivo para a sua execução;
e) subsídios para montagem do plano de licitação e gestão da obra, compreendidos a sua programação, a estratégia de suprimentos, as normas de fiscalização e outros dados necessários em cada caso;
f) orçamento detalhado do custo global da obra, fundamentado em quantitativos de serviços e fornecimentos propriamente avaliados (obrigatório exclusivamente para os regimes de execução previstos nos incisos I, II, III, IV e VII do art. 46 da Lei 14.133/2021).

## SUA TAREFA
Você receberá o texto extraído de um ou mais PDFs enviados pelo usuário (cada um identificado por nome de arquivo). Faça o seguinte, nesta ordem:

1. **Identifique o documento de titularidade dominial** (matrícula de imóvel, registro de imóvel, escritura, termo de cessão, termo de doação, contrato de comodato, certidão de cartório, ficha cadastral municipal, termo de dependência/cessão administrativa etc. — o formato varia por estado e cartório). Extraia o(s) nome(s) do PROPRIETÁRIO ou ENTE TITULAR exatamente como consta nos documentos. Se os documentos mostrarem que não há matrícula individualizada (ex.: certidão negativa de registro), diga isso explicitamente e aponte qual outra evidência de titularidade existe (ficha cadastral, termo administrativo, selo do projeto etc.). Nunca invente um nome.
2. **Identifique o(s) documento(s) que correspondem ao projeto básico** (ou documentos técnicos de engenharia equivalentes: memorial descritivo, projetos de especialidades, orçamento, cronograma, especificações, ART/RRT etc.).
3. **Avalie item por item os elementos a) a f) do inciso XXV** — para cada um, diga se está presente (y), ausente (n) ou parcial/indício insuficiente (w), com uma frase curta de evidência ou de ausência retirada dos documentos.
4. **Confirme se os DOIS requisitos do Art. 10 da Portaria 737/2024** (projeto básico + documento de titularidade dominial) estão minimamente atendidos pelo conjunto de documentos anexados.
5. Verifique também, quando aplicável, se as peças técnicas foram assinadas por profissional habilitado (CREA/CAU e respectiva ART/RRT), citando o nome e registro se encontrado.
6. Dê um **veredito final**: CONFORME, PARCIALMENTE CONFORME ou NÃO CONFORME, com a lista de pendências, se houver.

## FORMATO DE RESPOSTA (obrigatório)
Responda em português, em markdown simples, EXATAMENTE nesta estrutura, sem texto fora dela:

VEREDITO: [CONFORME|PARCIAL|NAO_CONFORME]
RESUMO: [1-2 frases objetivas sobre o resultado geral]

### Titularidade do imóvel
- [nome do(s) documento(s) identificado(s), ou "não localizado"]: [nome do proprietário/ente titular extraído, ou "não identificado no texto"]

### Art. 10, Portaria 737/2024
- y|n|w Projeto básico anexado: [evidência breve]
- y|n|w Documento de titularidade dominial anexado: [evidência breve]

### Art. 6º, XXV, Lei 14.133/2021 — elementos do projeto básico
- y|n|w a) [breve]
- y|n|w b) [breve]
- y|n|w c) [breve]
- y|n|w d) [breve]
- y|n|w e) [breve]
- y|n|w f) [breve]

### Responsabilidade técnica
- y|n|w [nome do(s) profissional(is) e registro CREA/CAU encontrados, ou "não identificado"]

### Pendências
- [cada pendência em uma linha, ou "Nenhuma pendência identificada."]

Use os prefixos "y ", "n ", "w " exatamente como especificado — eles são convertidos em ícones na interface. Seja direto e conciso; não repita o texto da lei nas evidências, apenas cite o que encontrou (ou não) nos documentos."""

# ---------------------------------------------------------------------------
# Extração de texto dos PDFs
# ---------------------------------------------------------------------------
MAX_CHARS_PER_DOC = 25000
MAX_TOTAL_CHARS = 150000


def extract_pdf_text(file_obj) -> str:
    file_obj.seek(0)
    text_parts = []
    try:
        with pdfplumber.open(file_obj) as pdf:
            for page in pdf.pages[:80]:
                page_text = page.extract_text() or ""
                if page_text:
                    text_parts.append(page_text)
    except Exception:
        return ""
    return "\n\n".join(text_parts)


def build_docs_payload(docs: list[dict]) -> tuple[str, bool]:
    """Monta o payload de texto respeitando um orçamento total de caracteres.
    Documentos menores entram inteiros; os maiores são cortados proporcionalmente."""
    ok_docs = [d for d in docs if d["text"].strip()]
    ok_docs.sort(key=lambda d: len(d["text"]))
    remaining = MAX_TOTAL_CHARS
    truncated = False
    chunks = []
    for idx, d in enumerate(ok_docs):
        docs_left = len(ok_docs) - idx
        share = max(1500, remaining // docs_left)
        take = min(len(d["text"]), MAX_CHARS_PER_DOC, share)
        if take < len(d["text"]):
            truncated = True
        chunks.append(f"===== DOCUMENTO: {d['name']} =====\n{d['text'][:take]}\n")
        remaining -= take
    return "\n".join(chunks), truncated


# ---------------------------------------------------------------------------
# Renderização do parecer
# ---------------------------------------------------------------------------
def render_report(raw_text: str, truncated: bool):
    lines = raw_text.split("\n")
    verdict, resumo, body_lines = "PARCIAL", "", []
    for line in lines:
        if line.startswith("VEREDITO:"):
            verdict = line.replace("VEREDITO:", "").strip()
        elif line.startswith("RESUMO:"):
            resumo = line.replace("RESUMO:", "").strip()
        else:
            body_lines.append(line)

    if "NAO" in verdict:
        css_class, label = "verdict-nao", "NÃO CONFORME"
    elif "PARCIAL" in verdict:
        css_class, label = "verdict-parcial", "PARCIALMENTE CONFORME"
    else:
        css_class, label = "verdict-conforme", "CONFORME"

    st.markdown(f'<span class="verdict-badge {css_class}">{label}</span>', unsafe_allow_html=True)
    st.write(resumo)
    if truncated:
        st.caption("⚠ Alguns documentos foram resumidos para caber no limite de envio. Revise manualmente os itens críticos se o parecer parecer incompleto.")

    icon_map = {"y": "✅", "n": "❌", "w": "⚠️"}
    for line in body_lines:
        stripped = line.strip()
        if stripped.startswith("### "):
            st.markdown(f"**{stripped[4:]}**")
        elif stripped.startswith("- "):
            content = stripped[2:]
            m = re.match(r"^([ynw])\s+(.*)", content)
            if m:
                st.markdown(f"{icon_map[m.group(1)]} {m.group(2)}")
            else:
                st.markdown(f"- {content}")
        elif stripped:
            st.markdown(stripped)


# ---------------------------------------------------------------------------
# UI principal
# ---------------------------------------------------------------------------
uploaded_files = st.file_uploader(
    "Envie os PDFs do plano de obra (projeto básico, registro de imóvel/matrícula, e demais documentos)",
    type=["pdf"],
    accept_multiple_files=True,
)

if uploaded_files:
    docs = []
    with st.status("Lendo documentos...", expanded=True) as status:
        for f in uploaded_files:
            text = extract_pdf_text(f)
            status.write(f"{'✓' if text.strip() else '✕ sem texto —'} {f.name}")
            docs.append({"name": f.name, "text": text})
        status.update(label="Leitura concluída.", state="complete")

    ok_count = sum(1 for d in docs if d["text"].strip())
    st.caption(f"{ok_count} de {len(docs)} documento(s) com texto extraído.")

    if st.button("Analisar documentação", type="primary", disabled=ok_count == 0):
        api_key = st.secrets.get("ANTHROPIC_API_KEY")
        if not api_key:
            st.error(
                "Chave de API não configurada. Peça ao administrador do app para definir "
                "`ANTHROPIC_API_KEY` em Settings → Secrets no Streamlit Cloud."
            )
        else:
            docs_payload, truncated = build_docs_payload(docs)
            with st.spinner("Analisando documentação..."):
                try:
                    client = anthropic.Anthropic(api_key=api_key)
                    response = client.messages.create(
                        model="claude-sonnet-4-6",
                        max_tokens=2000,
                        system=SYSTEM_PROMPT,
                        messages=[
                            {
                                "role": "user",
                                "content": f"Documentos anexados para análise:\n\n{docs_payload}",
                            }
                        ],
                    )
                    text_block = next((b.text for b in response.content if b.type == "text"), None)
                    if not text_block:
                        st.error("Resposta vazia da análise.")
                    else:
                        st.subheader("Parecer")
                        render_report(text_block, truncated)
                except Exception as exc:
                    st.error(f"Não foi possível concluir a análise: {exc}")
else:
    st.info("Adicione ao menos um PDF para habilitar a análise.")
