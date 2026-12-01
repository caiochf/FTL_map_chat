"""Gera a apresentacao curta e editavel do Atlas SP."""

from __future__ import annotations

from pathlib import Path

import qrcode
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
APP_SCREENSHOT = Path("/tmp/atlas-sp-app.png")
APP_URL = "https://atlas-sp-chat.streamlit.app/"

W = 13.333
H = 7.5

BG = "F4F6F8"
SURFACE = "FFFFFF"
TEXT = "17202B"
MUTED = "687585"
BORDER = "DCE2E8"
ORANGE = "D98218"
ORANGE_SOFT = "FFF4E5"
GREEN = "22A957"
GREEN_SOFT = "ECF9F1"
RED = "DC3E42"
BLUE = "3468B2"

FONT = "Aptos"
FONT_DISPLAY = "Aptos Display"


def rgb(hex_color: str) -> RGBColor:
    return RGBColor.from_string(hex_color)


def add_rect(slide, x, y, w, h, fill=SURFACE, line=BORDER, radius=True):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line)
    shape.line.width = Pt(1)
    return shape


def add_text(
    slide,
    text,
    x,
    y,
    w,
    h,
    *,
    size=18,
    color=TEXT,
    bold=False,
    font=FONT,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    margin=0,
    line_spacing=1.05,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    paragraph = tf.paragraphs[0]
    paragraph.alignment = align
    paragraph.line_spacing = line_spacing
    run = paragraph.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    return box


def add_rich_text(slide, parts, x, y, w, h, *, size=18, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    for text, bold, color in parts:
        run = p.add_run()
        run.text = text
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(color)
    return box


def add_kicker(slide, text, x=0.65, y=0.38):
    add_text(slide, text.upper(), x, y, 4.5, 0.28, size=9, color=MUTED, bold=True)


def add_title(slide, title, subtitle=None, kicker=None):
    if kicker:
        add_kicker(slide, kicker)
    add_text(
        slide,
        title,
        0.65,
        0.72,
        12.0,
        0.72,
        size=28,
        bold=True,
        font=FONT_DISPLAY,
    )
    if subtitle:
        add_text(slide, subtitle, 0.65, 1.42, 11.8, 0.48, size=13, color=MUTED)


def add_footer(slide, number):
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(7.14), Inches(12.03), Inches(0.015)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = rgb(BORDER)
    line.line.fill.background()
    add_text(slide, "ATLAS SP", 0.65, 7.2, 1.5, 0.2, size=8, color=MUTED, bold=True)
    add_text(slide, f"{number:02d}", 12.15, 7.2, 0.5, 0.2, size=8, color=MUTED, bold=True, align=PP_ALIGN.RIGHT)


def add_pill(slide, text, x, y, w, *, fill=ORANGE_SOFT, color=ORANGE):
    shape = add_rect(slide, x, y, w, 0.38, fill=fill, line=fill)
    add_text(
        slide,
        text,
        x,
        y,
        w,
        0.38,
        size=10,
        color=color,
        bold=True,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    return shape


def add_card(slide, x, y, w, h, title, body, *, accent=ORANGE, number=None):
    add_rect(slide, x, y, w, h)
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.06), Inches(h)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = rgb(accent)
    bar.line.fill.background()
    if number is not None:
        circle = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(x + 0.24), Inches(y + 0.24), Inches(0.42), Inches(0.42)
        )
        circle.fill.solid()
        circle.fill.fore_color.rgb = rgb(accent)
        circle.line.fill.background()
        add_text(
            slide,
            str(number),
            x + 0.24,
            y + 0.24,
            0.42,
            0.42,
            size=11,
            color=SURFACE,
            bold=True,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
        )
        title_x = x + 0.78
        title_w = w - 1.0
    else:
        title_x = x + 0.28
        title_w = w - 0.52
    add_text(slide, title, title_x, y + 0.23, title_w, 0.38, size=15, bold=True)
    add_text(slide, body, x + 0.28, y + 0.76, w - 0.52, h - 0.93, size=11, color=MUTED, line_spacing=1.12)


def add_arrow(slide, x1, y1, x2, y2, color=BORDER):
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    line.line.color.rgb = rgb(color)
    line.line.width = Pt(2)
    line.line.end_arrowhead = True
    return line


def add_bullets(slide, items, x, y, w, h, *, size=14, color=TEXT, bullet_color=GREEN):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for index, item in enumerate(items):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.text = f"●  {item}"
        p.font.name = FONT
        p.font.size = Pt(size)
        p.font.color.rgb = rgb(color)
        p.space_after = Pt(10)
        # O marcador usa a mesma cor do texto por limitação do formato;
        # o verde aparece na barra lateral do cartão.
    return box


def new_slide(prs, number, *, footer=True):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    accent = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(0.08)
    )
    accent.fill.solid()
    accent.fill.fore_color.rgb = rgb(ORANGE)
    accent.line.fill.background()
    if footer:
        add_footer(slide, number)
    return slide


def build() -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    qr_path = OUT / "qr_atlas_sp.png"
    qrcode.make(APP_URL).save(qr_path)
    screenshot_crop = Path("/tmp/atlas-sp-app-crop.png")
    if APP_SCREENSHOT.exists():
        with Image.open(APP_SCREENSHOT) as screenshot:
            largura, altura = screenshot.size
            altura_crop = min(altura, round(largura / (16 / 9)))
            screenshot.crop((0, 0, largura, altura_crop)).save(screenshot_crop)

    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "Atlas SP — RAG geoespacial"
    prs.core_properties.subject = "Apresentação de 5 minutos"
    prs.core_properties.author = "Atlas SP"

    # 1 — Capa
    slide = new_slide(prs, 1, footer=False)
    add_kicker(slide, "RAG geoespacial para segurança pública", 0.72, 0.58)
    add_text(slide, "Atlas SP", 0.72, 1.18, 5.1, 0.95, size=42, bold=True, font=FONT_DISPLAY)
    add_text(
        slide,
        "Converse com o mapa\ne com os dados.",
        0.72,
        2.12,
        5.0,
        1.35,
        size=29,
        color=TEXT,
        bold=True,
        font=FONT_DISPLAY,
        line_spacing=0.95,
    )
    add_text(
        slide,
        "Uma aplicação que transforma um recorte espacial em análise integrada, visualização e conversa com o Gemini.",
        0.72,
        3.66,
        4.7,
        1.0,
        size=15,
        color=MUTED,
        line_spacing=1.15,
    )
    add_pill(slide, "2023–2026", 0.72, 5.0, 1.25)
    add_pill(slide, "3 fontes", 2.08, 5.0, 1.15, fill=GREEN_SOFT, color=GREEN)
    add_pill(slide, "Gemini", 3.34, 5.0, 1.05, fill="EEF3FB", color=BLUE)
    if APP_SCREENSHOT.exists():
        add_rect(slide, 5.75, 0.73, 6.88, 5.96, fill=SURFACE, line=BORDER)
        slide.shapes.add_picture(
            str(APP_SCREENSHOT), Inches(5.88), Inches(0.86), width=Inches(6.62), height=Inches(4.14)
        )
        add_text(slide, "Aplicação publicada", 6.05, 5.25, 2.2, 0.3, size=10, color=GREEN, bold=True)
        link = add_text(slide, "atlas-sp-chat.streamlit.app", 6.05, 5.65, 4.5, 0.35, size=13, color=ORANGE, bold=True)
        link.text_frame.paragraphs[0].runs[0].hyperlink.address = APP_URL
        add_text(slide, "Projeto final • apresentação de 5 minutos", 6.05, 6.1, 4.6, 0.3, size=10, color=MUTED)

    # 2 — Problema
    slide = new_slide(prs, 2)
    add_title(
        slide,
        "O problema não é falta de dados. É falta de contexto.",
        "Informações relevantes existem, mas chegam em formatos e escalas espaciais diferentes.",
        "Problema",
    )
    add_card(slide, 0.65, 2.05, 3.8, 2.15, "Infosiga", "Sinistros georreferenciados em latitude e longitude.", accent=ORANGE, number="P")
    add_card(slide, 4.77, 2.05, 3.8, 2.15, "SSP-SP", "Ocorrências consolidadas por município e mês.", accent=GREEN, number="M")
    add_card(slide, 8.89, 2.05, 3.8, 2.15, "Notícias", "Documentos associados a tópicos e municípios.", accent=BLUE, number="D")
    add_rect(slide, 0.65, 4.62, 12.04, 1.55, fill=SURFACE, line=BORDER)
    add_rich_text(
        slide,
        [
            ("Desafio: ", True, ORANGE),
            ("como consultar tudo isso por ", False, TEXT),
            ("área, período e tema", True, TEXT),
            (" sem exigir que o usuário domine GIS ou cada base?", False, TEXT),
        ],
        1.0,
        5.02,
        11.3,
        0.6,
        size=19,
        align=PP_ALIGN.CENTER,
    )
    add_text(slide, "645 municípios", 1.05, 6.38, 2.2, 0.3, size=11, color=MUTED, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, "29 tópicos", 4.15, 6.38, 2.2, 0.3, size=11, color=MUTED, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, "2023–2026", 7.2, 6.38, 2.2, 0.3, size=11, color=MUTED, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, "3 escalas de dados", 10.15, 6.38, 2.2, 0.3, size=11, color=MUTED, bold=True, align=PP_ALIGN.CENTER)

    # 3 — Fluxo
    slide = new_slide(prs, 3)
    add_title(
        slide,
        "Da área no mapa à resposta em linguagem natural",
        "O fluxo mantém a lógica do notebook e separa filtragem, recuperação e visualização.",
        "Solução",
    )
    steps = [
        ("1", "Recorte", "Polígono ou retângulo"),
        ("2", "Municípios", "Interseção espacial"),
        ("3", "Taxonomia", "Classificação do tema"),
        ("4", "RAG", "Três fontes filtradas"),
        ("5", "Gemini", "Chat + ações no mapa"),
    ]
    x_positions = [0.65, 3.14, 5.63, 8.12, 10.61]
    colors = [ORANGE, GREEN, BLUE, ORANGE, GREEN]
    for index, ((number, title, body), x, color) in enumerate(zip(steps, x_positions, colors)):
        add_rect(slide, x, 2.25, 2.07, 2.18, fill=SURFACE, line=BORDER)
        circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.73), Inches(2.52), Inches(0.62), Inches(0.62))
        circle.fill.solid()
        circle.fill.fore_color.rgb = rgb(color)
        circle.line.fill.background()
        add_text(slide, number, x + 0.73, 2.52, 0.62, 0.62, size=16, color=SURFACE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(slide, title, x + 0.16, 3.34, 1.75, 0.34, size=15, bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, body, x + 0.16, 3.78, 1.75, 0.42, size=10, color=MUTED, align=PP_ALIGN.CENTER)
        if index < len(steps) - 1:
            add_arrow(slide, x + 2.12, 3.32, x + 2.42, 3.32, color=MUTED)
    add_rect(slide, 0.65, 4.82, 12.04, 1.42, fill=GREEN_SOFT, line="C6EBD4")
    add_text(slide, "Princípio de confiança", 0.95, 5.08, 2.3, 0.35, size=13, color=GREEN, bold=True)
    add_text(
        slide,
        "Os dados completos permanecem locais. A LLM recebe um contexto compacto e consulta o recorte completo por funções quando necessário.",
        3.35,
        5.02,
        8.85,
        0.65,
        size=14,
        color=TEXT,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # 4 — Interface
    slide = new_slide(prs, 4)
    add_title(slide, "Uma interface, três tarefas", "Mapa, parâmetros e conversa permanecem visíveis no mesmo contexto.", "Demonstração")
    if screenshot_crop.exists():
        add_rect(slide, 0.65, 2.02, 8.15, 4.65, fill=SURFACE, line=BORDER)
        slide.shapes.add_picture(
            str(screenshot_crop),
            Inches(0.77),
            Inches(2.14),
            width=Inches(7.91),
            height=Inches(4.45),
        )
    add_card(slide, 9.15, 2.02, 3.54, 1.27, "1. Selecione", "Desenhe a área e escolha os anos.", accent=ORANGE)
    add_card(slide, 9.15, 3.53, 3.54, 1.27, "2. Pergunte", "A taxonomia direciona os filtros.", accent=GREEN)
    add_card(slide, 9.15, 5.04, 3.54, 1.27, "3. Explore", "Continue o chat e altere o mapa.", accent=BLUE)

    # 5 — Diferenciais
    slide = new_slide(prs, 5)
    add_title(slide, "O que torna o Atlas SP diferente", "Não é apenas um chatbot sobre uma planilha.", "Novidade e originalidade")
    add_card(slide, 0.65, 2.0, 5.82, 1.75, "Mapa como entrada da consulta", "A geografia define o universo de análise antes da pergunta.", accent=ORANGE, number="01")
    add_card(slide, 6.87, 2.0, 5.82, 1.75, "RAG multiescala", "Pontos, agregados municipais e documentos convivem no mesmo fluxo.", accent=GREEN, number="02")
    add_card(slide, 0.65, 4.1, 5.82, 1.75, "Agente com limites espaciais", "Calor e pontos só aparecem quando a fonte possui latitude e longitude.", accent=BLUE, number="03")
    add_card(slide, 6.87, 4.1, 5.82, 1.75, "Análise rastreável", "Contagens, tokens, fontes, limitações e dados filtrados podem ser exportados.", accent=ORANGE, number="04")
    add_text(slide, "Replicável para outras regiões, temas e instituições", 0.65, 6.32, 12.04, 0.34, size=14, color=GREEN, bold=True, align=PP_ALIGN.CENTER)

    # 6 — Implementação
    slide = new_slide(prs, 6)
    add_title(slide, "Implementado, publicado e extensível", "A primeira versão já percorre todo o caminho entre seleção espacial e resposta.", "Aspectos técnicos e viabilidade")
    add_rect(slide, 0.65, 2.0, 5.85, 4.45, fill=SURFACE, line=BORDER)
    add_text(slide, "Arquitetura", 0.97, 2.3, 2.2, 0.4, size=17, bold=True)
    layers = [
        ("Interface", "Streamlit + Folium", ORANGE),
        ("Geoprocessamento", "GeoPandas + Shapely", GREEN),
        ("Inteligência", "Gemini + function calling", BLUE),
        ("Dados", "GeoParquet + CSV", ORANGE),
        ("Entrega", "GitHub Actions + Streamlit Cloud", GREEN),
    ]
    for i, (name, tech, color) in enumerate(layers):
        y = 2.95 + i * 0.61
        add_rect(slide, 0.98, y, 5.18, 0.46, fill=BG, line=BG)
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(1.16), Inches(y + 0.12), Inches(0.2), Inches(0.2))
        dot.fill.solid(); dot.fill.fore_color.rgb = rgb(color); dot.line.fill.background()
        add_text(slide, name, 1.52, y + 0.08, 1.65, 0.28, size=11, bold=True)
        add_text(slide, tech, 3.15, y + 0.08, 2.7, 0.28, size=11, color=MUTED)
    add_rect(slide, 6.87, 2.0, 5.82, 4.45, fill=SURFACE, line=BORDER)
    add_text(slide, "Evidências de funcionamento", 7.2, 2.3, 4.8, 0.4, size=17, bold=True)
    add_bullets(
        slide,
        [
            "Aplicação pública e responsiva",
            "Chat em streaming e memória de conversa",
            "Visualizações e ferramentas do agente",
            "Testes automáticos dos contratos de dados",
            "Relatório e pacote de dados exportável",
            "Chave própria por usuário ou modo demonstração",
        ],
        7.2,
        2.98,
        4.95,
        2.85,
        size=13,
    )
    add_text(slide, "Limitação assumida: a qualidade depende da cobertura e atualização das fontes.", 7.2, 5.92, 4.9, 0.35, size=10, color=MUTED)

    # 7 — Fechamento
    slide = new_slide(prs, 7, footer=False)
    add_kicker(slide, "Fechamento", 0.75, 0.58)
    add_text(slide, "Do mapa à decisão,\nem uma conversa.", 0.75, 1.2, 6.1, 1.35, size=36, bold=True, font=FONT_DISPLAY, line_spacing=0.95)
    add_text(
        slide,
        "O Atlas SP torna dados públicos geoespaciais mais acessíveis, exploráveis e úteis — sem esconder suas escalas e limitações.",
        0.75,
        2.85,
        5.7,
        1.05,
        size=17,
        color=MUTED,
        line_spacing=1.12,
    )
    add_text(slide, "Perguntas para testar", 0.75, 4.27, 2.4, 0.35, size=13, color=GREEN, bold=True)
    prompts = [
        "Compare os acidentes entre os anos.",
        "Onde houve maior concentração de roubos?",
        "Mostre no mapa apenas ocorrências fatais.",
    ]
    for i, prompt in enumerate(prompts):
        add_text(slide, f"{i + 1:02d}  {prompt}", 0.75, 4.78 + i * 0.52, 5.75, 0.32, size=12, color=TEXT)
    add_rect(slide, 7.34, 0.78, 5.25, 5.95, fill=SURFACE, line=BORDER)
    slide.shapes.add_picture(str(qr_path), Inches(8.33), Inches(1.38), width=Inches(3.25), height=Inches(3.25))
    add_text(slide, "Acesse a demonstração", 7.75, 4.96, 4.4, 0.38, size=17, bold=True, align=PP_ALIGN.CENTER)
    url_box = add_text(slide, "atlas-sp-chat.streamlit.app", 7.75, 5.53, 4.4, 0.38, size=13, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)
    url_box.text_frame.paragraphs[0].runs[0].hyperlink.address = APP_URL
    add_pill(slide, "Obrigado", 9.3, 6.13, 1.32, fill=GREEN_SOFT, color=GREEN)

    output = OUT / "Atlas_SP_apresentacao_5min.pptx"
    prs.save(output)
    return output


if __name__ == "__main__":
    path = build()
    print(path)
