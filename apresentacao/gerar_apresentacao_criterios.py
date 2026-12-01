"""Gera a versão da apresentação alinhada aos critérios de avaliação."""

from __future__ import annotations

from pathlib import Path

import qrcode
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from gerar_apresentacao import (
    APP_SCREENSHOT,
    APP_URL,
    BG,
    BLUE,
    BORDER,
    FONT,
    FONT_DISPLAY,
    GREEN,
    GREEN_SOFT,
    H,
    MUTED,
    ORANGE,
    ORANGE_SOFT,
    RED,
    SURFACE,
    TEXT,
    W,
    add_arrow,
    add_bullets,
    add_card,
    add_footer,
    add_kicker,
    add_pill,
    add_rect,
    add_rich_text,
    add_text,
    add_title,
    new_slide,
    rgb,
)


OUT = Path(__file__).resolve().parent


def criterion(slide, text: str):
    add_pill(slide, text.upper(), 10.37, 0.35, 2.3, fill="EEF1F4", color=MUTED)


def metric(slide, value, label, x, y, color=ORANGE):
    add_rect(slide, x, y, 2.25, 0.92, fill=SURFACE, line=BORDER)
    add_text(slide, value, x + 0.18, y + 0.11, 0.88, 0.42, size=20, bold=True, color=color)
    add_text(slide, label, x + 0.9, y + 0.18, 1.15, 0.35, size=10, color=MUTED)


def screenshot_crop() -> Path:
    output = Path("/tmp/atlas-sp-app-criterios.png")
    if APP_SCREENSHOT.exists():
        with Image.open(APP_SCREENSHOT) as image:
            largura, altura = image.size
            altura_crop = min(altura, round(largura / (16 / 9)))
            image.crop((0, 0, largura, altura_crop)).save(output)
    return output


def build() -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    qr_path = OUT / "qr_atlas_sp.png"
    qrcode.make(APP_URL).save(qr_path)
    screenshot = screenshot_crop()

    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "Atlas SP — apresentação para avaliação"
    prs.core_properties.subject = "Apresentação de 5 minutos alinhada aos critérios"
    prs.core_properties.author = "Atlas SP"

    # 1 — Pitch e contexto
    slide = new_slide(prs, 1, footer=False)
    add_kicker(slide, "Projeto final • 5 minutos", 0.72, 0.55)
    add_text(slide, "Atlas SP", 0.72, 1.08, 4.8, 0.8, size=40, bold=True, font=FONT_DISPLAY)
    add_text(
        slide,
        "RAG geoespacial para\nsegurança pública",
        0.72,
        1.95,
        4.9,
        1.2,
        size=28,
        bold=True,
        font=FONT_DISPLAY,
        line_spacing=0.95,
    )
    add_text(
        slide,
        "O usuário desenha uma área, escolhe o período e conversa com três fontes de dados respeitando a escala espacial de cada uma.",
        0.72,
        3.45,
        4.75,
        1.05,
        size=15,
        color=MUTED,
        line_spacing=1.12,
    )
    metric(slide, "645", "municípios", 0.72, 4.88, GREEN)
    metric(slide, "29", "tópicos", 3.02, 4.88, BLUE)
    add_pill(slide, "2023–2026", 0.72, 6.05, 1.28)
    add_pill(slide, "3 fontes", 2.12, 6.05, 1.15, fill=GREEN_SOFT, color=GREEN)
    add_pill(slide, "app público", 3.4, 6.05, 1.28, fill="EEF3FB", color=BLUE)
    if screenshot.exists():
        add_rect(slide, 5.75, 0.72, 6.88, 5.97, fill=SURFACE, line=BORDER)
        slide.shapes.add_picture(str(screenshot), Inches(5.88), Inches(0.86), width=Inches(6.62), height=Inches(3.72))
        add_text(slide, "PROPOSTA", 6.08, 4.92, 1.2, 0.25, size=9, color=ORANGE, bold=True)
        add_text(slide, "Do mapa à decisão, em uma conversa.", 6.08, 5.32, 5.7, 0.48, size=21, bold=True)
        link = add_text(slide, "atlas-sp-chat.streamlit.app", 6.08, 6.0, 4.7, 0.32, size=12, color=ORANGE, bold=True)
        link.text_frame.paragraphs[0].runs[0].hyperlink.address = APP_URL

    # 2 — Novidade e originalidade
    slide = new_slide(prs, 2)
    add_title(
        slide,
        "O mapa deixa de ser ilustração e vira consulta",
        "O diferencial está na combinação entre seleção espacial, RAG multiescala e ações controladas do agente.",
        "Problema e proposta",
    )
    criterion(slide, "1 • Novidade")
    add_rect(slide, 0.65, 2.02, 3.28, 3.95, fill="FFF8EF", line="F1D7B2")
    add_text(slide, "Problema", 0.98, 2.35, 1.5, 0.35, size=17, color=ORANGE, bold=True)
    add_text(
        slide,
        "Dados públicos de segurança existem, mas estão fragmentados e usam formatos e escalas espaciais diferentes.",
        0.98,
        2.92,
        2.63,
        1.18,
        size=15,
        color=TEXT,
        line_spacing=1.1,
    )
    add_text(slide, "Resultado", 0.98, 4.42, 1.5, 0.3, size=11, color=MUTED, bold=True)
    add_text(slide, "A análise integrada exige GIS, domínio das bases e múltiplas ferramentas.", 0.98, 4.82, 2.58, 0.68, size=12, color=MUTED)
    add_card(slide, 4.28, 2.02, 4.05, 1.68, "Entrada espacial", "A área desenhada define o universo da consulta antes do prompt.", accent=ORANGE, number="01")
    add_card(slide, 8.64, 2.02, 4.05, 1.68, "RAG multiescala", "Pontos, agregados municipais e documentos no mesmo fluxo.", accent=GREEN, number="02")
    add_card(slide, 4.28, 4.03, 4.05, 1.68, "Agente com limites", "Funções alteram o mapa sem modificar o recorte do RAG.", accent=BLUE, number="03")
    add_card(slide, 8.64, 4.03, 4.05, 1.68, "Replicável", "Troque malha, taxonomia e adaptadores para outro contexto.", accent=ORANGE, number="04")
    add_text(slide, "Não se afirma que chat com mapas seja inédito; a originalidade está na arquitetura aplicada ao problema e na disciplina espacial.", 0.65, 6.36, 12.04, 0.34, size=11, color=MUTED, align=PP_ALIGN.CENTER)

    # 3 — Aspectos técnicos
    slide = new_slide(prs, 3)
    add_title(
        slide,
        "Filtros determinísticos, LLM onde ela agrega valor",
        "A geometria e os dados são tratados por código; o Gemini classifica, sintetiza e aciona funções.",
        "Arquitetura",
    )
    criterion(slide, "2 • Técnica")
    steps = [
        ("Área", "intersects", ORANGE),
        ("Municípios", "IBGE", GREEN),
        ("Taxonomia", "29 tópicos", BLUE),
        ("Filtros", "ano + tema", ORANGE),
        ("Gemini", "chat + tools", GREEN),
    ]
    for i, (title, sub, color) in enumerate(steps):
        x = 0.65 + i * 2.49
        add_rect(slide, x, 2.12, 2.05, 1.48, fill=SURFACE, line=BORDER)
        add_text(slide, f"0{i + 1}", x + 0.18, 2.32, 0.45, 0.3, size=10, color=color, bold=True)
        add_text(slide, title, x + 0.18, 2.75, 1.68, 0.34, size=14, bold=True)
        add_text(slide, sub, x + 0.18, 3.17, 1.68, 0.25, size=10, color=MUTED)
        if i < 4:
            add_arrow(slide, x + 2.08, 2.86, x + 2.4, 2.86, color=MUTED)
    add_rect(slide, 0.65, 4.03, 7.48, 2.12, fill=SURFACE, line=BORDER)
    add_text(slide, "Escolhas justificadas", 0.97, 4.33, 2.8, 0.35, size=16, bold=True)
    add_bullets(
        slide,
        [
            "GeoPandas/Shapely para operações espaciais reproduzíveis",
            "GeoParquet para carregar geometrias com menos custo",
            "Contexto compacto + funções para reduzir tokens sem perder dados",
        ],
        0.97,
        4.85,
        6.8,
        1.15,
        size=12,
    )
    add_rect(slide, 8.47, 4.03, 4.22, 2.12, fill="EEF3FB", line="C9D8EF")
    add_text(slide, "Alternativa considerada", 8.78, 4.33, 2.85, 0.35, size=15, color=BLUE, bold=True)
    add_text(
        slide,
        "Vector DB e embeddings podem ampliar a busca documental. Para a primeira versão, filtros estruturados preservam contagens exatas e são mais simples de auditar.",
        8.78,
        4.87,
        3.55,
        1.02,
        size=11,
        color=TEXT,
        line_spacing=1.08,
    )

    # 4 — Tecnologias espaciais
    slide = new_slide(prs, 4)
    add_title(
        slide,
        "Precisão espacial sem criar falsa precisão",
        "Cada fonte é visualizada na escala em que foi produzida.",
        "Ecossistema geoespacial",
    )
    criterion(slide, "4 • Espacial")
    sources = [
        ("Infosiga", "PONTO", "Latitude/longitude", ORANGE),
        ("SSP-SP", "MUNICÍPIO", "Agregado mensal", GREEN),
        ("Notícias", "MUNICÍPIO", "Documento associado", BLUE),
    ]
    for i, (name, scale, desc, color) in enumerate(sources):
        y = 2.02 + i * 1.3
        add_rect(slide, 0.65, y, 4.06, 1.02, fill=SURFACE, line=BORDER)
        add_text(slide, name, 0.95, y + 0.18, 1.25, 0.28, size=14, bold=True)
        add_pill(slide, scale, 2.22, y + 0.16, 1.03, fill="EEF1F4", color=color)
        add_text(slide, desc, 3.35, y + 0.22, 1.06, 0.42, size=10, color=MUTED)
    add_rect(slide, 5.05, 2.02, 7.64, 3.62, fill=SURFACE, line=BORDER)
    add_text(slide, "Operações geoespaciais", 5.4, 2.34, 3.2, 0.35, size=17, bold=True)
    spatial = [
        ("01", "Desenho da região", "Folium / OpenStreetMap"),
        ("02", "Interseção municipal", "Malha IBGE • intersects"),
        ("03", "Ponto no polígono", "Infosiga • within"),
        ("04", "Camada adequada", "calor, pontos ou municípios"),
    ]
    for i, (num, title, desc) in enumerate(spatial):
        x = 5.4 + (i % 2) * 3.47
        y = 3.0 + (i // 2) * 1.08
        add_text(slide, num, x, y, 0.38, 0.28, size=10, color=ORANGE, bold=True)
        add_text(slide, title, x + 0.46, y, 2.7, 0.28, size=12, bold=True)
        add_text(slide, desc, x + 0.46, y + 0.38, 2.7, 0.3, size=10, color=MUTED)
    add_rect(slide, 0.65, 5.95, 12.04, 0.64, fill=GREEN_SOFT, line="C6EBD4")
    add_rich_text(
        slide,
        [
            ("Regra de confiança: ", True, GREEN),
            ("fontes municipais não habilitam visualizações que exigem posições exatas.", False, TEXT),
        ],
        0.95,
        6.16,
        11.4,
        0.3,
        size=13,
        align=PP_ALIGN.CENTER,
    )

    # 5 — Implementação e disponibilização
    slide = new_slide(prs, 5)
    add_title(
        slide,
        "Da prova de conceito ao produto demonstrável",
        "A aplicação está publicada e o fluxo principal pode ser executado de ponta a ponta.",
        "Entrega",
    )
    criterion(slide, "5 • Implementação")
    if screenshot.exists():
        add_rect(slide, 0.65, 2.02, 6.35, 4.35, fill=SURFACE, line=BORDER)
        slide.shapes.add_picture(str(screenshot), Inches(0.77), Inches(2.14), width=Inches(6.11), height=Inches(3.44))
        add_text(slide, "Aplicação operacional no Streamlit Cloud", 0.95, 5.82, 4.9, 0.3, size=12, color=GREEN, bold=True)
    evidence = [
        ("Publicação", "URL pública e atualização por push", GREEN),
        ("Versionamento", "GitHub + histórico de commits", BLUE),
        ("CI", "Testes de dados e exportação", ORANGE),
        ("Documentação", "README, instalação e limitações", GREEN),
        ("Evidências", "Relatório + ZIP do recorte", BLUE),
    ]
    for i, (title, body, color) in enumerate(evidence):
        y = 2.02 + i * 0.85
        add_rect(slide, 7.35, y, 5.34, 0.68, fill=SURFACE, line=BORDER)
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(7.62), Inches(y + 0.2), Inches(0.24), Inches(0.24))
        dot.fill.solid(); dot.fill.fore_color.rgb = rgb(color); dot.line.fill.background()
        add_text(slide, title, 8.04, y + 0.13, 1.46, 0.28, size=11, bold=True)
        add_text(slide, body, 9.52, y + 0.13, 2.82, 0.3, size=10, color=MUTED)
    add_text(slide, "Deploy: atlas-sp-chat.streamlit.app", 7.35, 6.28, 5.34, 0.3, size=11, color=ORANGE, bold=True, align=PP_ALIGN.RIGHT)

    # 6 — Viabilidade
    slide = new_slide(prs, 6)
    add_title(
        slide,
        "Viável agora, evolutivo por arquitetura",
        "A primeira versão assume limites claros e mantém caminhos simples de expansão.",
        "Sustentabilidade",
    )
    criterion(slide, "6 • Viabilidade")
    add_card(slide, 0.65, 2.02, 3.78, 3.75, "Operação", "• Streamlit Cloud\n• Dados no repositório\n• Chave própria por usuário\n• Sem servidor dedicado", accent=GREEN)
    add_card(slide, 4.77, 2.02, 3.78, 3.75, "Manutenção", "• Fontes isoladas em adaptadores\n• Taxonomia editável\n• Testes de contrato\n• Exportação reproduzível", accent=BLUE)
    add_card(slide, 8.89, 2.02, 3.8, 3.75, "Limitações", "• Cobertura e atualização das fontes\n• Síntese da LLM exige conferência\n• Notícias podem ter ruído\n• Escala municipal não é ponto", accent=ORANGE)
    add_rect(slide, 0.65, 6.08, 12.04, 0.55, fill=SURFACE, line=BORDER)
    add_rich_text(
        slide,
        [
            ("Próximos passos: ", True, ORANGE),
            ("automatizar atualização das bases, avaliar respostas e ampliar fontes/territórios.", False, TEXT),
        ],
        0.93,
        6.25,
        11.45,
        0.28,
        size=12,
        align=PP_ALIGN.CENTER,
    )

    # 7 — Fechamento e demonstração
    slide = new_slide(prs, 7, footer=False)
    add_kicker(slide, "Síntese para a banca", 0.74, 0.55)
    add_text(slide, "Um projeto espacial,\ntécnico e disponível.", 0.74, 1.1, 6.0, 1.2, size=32, bold=True, font=FONT_DISPLAY, line_spacing=0.95)
    summary = [
        ("Novidade", "mapa como consulta"),
        ("Técnica", "filtros + tools"),
        ("Espacial", "escala respeitada"),
        ("Entrega", "app público + CI"),
        ("Viabilidade", "modular e BYOK"),
    ]
    for i, (title, body) in enumerate(summary):
        y = 2.72 + i * 0.62
        add_text(slide, f"0{i + 1}", 0.78, y, 0.38, 0.25, size=9, color=ORANGE, bold=True)
        add_text(slide, title, 1.25, y, 1.25, 0.27, size=11, bold=True)
        add_text(slide, body, 2.57, y, 2.45, 0.27, size=11, color=MUTED)
    add_text(slide, "Do mapa à decisão, em uma conversa.", 0.74, 6.15, 5.85, 0.4, size=15, color=GREEN, bold=True)
    add_rect(slide, 7.28, 0.78, 5.35, 5.95, fill=SURFACE, line=BORDER)
    slide.shapes.add_picture(str(qr_path), Inches(8.34), Inches(1.33), width=Inches(3.22), height=Inches(3.22))
    add_text(slide, "Demonstração ao vivo", 7.72, 4.88, 4.5, 0.38, size=18, bold=True, align=PP_ALIGN.CENTER)
    url = add_text(slide, "atlas-sp-chat.streamlit.app", 7.72, 5.5, 4.5, 0.34, size=13, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)
    url.text_frame.paragraphs[0].runs[0].hyperlink.address = APP_URL
    add_pill(slide, "Obrigado", 9.3, 6.12, 1.35, fill=GREEN_SOFT, color=GREEN)

    output = OUT / "Atlas_SP_apresentacao_criterios_5min.pptx"
    prs.save(output)
    return output


if __name__ == "__main__":
    print(build())
