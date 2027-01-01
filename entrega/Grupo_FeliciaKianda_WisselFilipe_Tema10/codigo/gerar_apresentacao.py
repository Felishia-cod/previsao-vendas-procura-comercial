# -*- coding: utf-8 -*-
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "analises" / "figuras"
OUT = ROOT / "apresentacao.pptx"

NAVY = RGBColor(0x0F, 0x27, 0x44)
NAVY2 = RGBColor(0x1B, 0x3A, 0x5F)
TEAL = RGBColor(0x00, 0x89, 0x7B)
ORANGE = RGBColor(0xF3, 0x9C, 0x12)
LIGHT = RGBColor(0xF3, 0xF6, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x5B, 0x6B, 0x7C)
BORDER = RGBColor(0xD9, 0xE2, 0xEC)
FONT = "Arial"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def _set_bg(slide, color):
    bg = slide.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = color


def _rect(slide, x, y, w, h, fill, line=None, line_w=0.75):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_w)
    sh.shadow.inherit = False
    return sh


def _textbox(slide, x, y, w, h, text="", size=14, color=TEXT, bold=False,
             italic=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
             margin=0.04, line_spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = text
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
    return tb


def _header(slide, title, kicker=""):
    _set_bg(slide, WHITE)
    _rect(slide, 0, 0, 13.333, 0.95, NAVY)
    _rect(slide, 0, 0.95, 13.333, 0.055, ORANGE)
    if kicker:
        _textbox(slide, 0.48, 0.09, 12.2, 0.24, kicker.upper(), size=9.5,
                 color=RGBColor(0x9F, 0xC4, 0xD8), bold=True)
        _textbox(slide, 0.48, 0.33, 12.2, 0.52, title, size=23, color=WHITE, bold=True)
    else:
        _textbox(slide, 0.48, 0.19, 12.2, 0.62, title, size=24, color=WHITE,
                 bold=True, anchor=MSO_ANCHOR.MIDDLE)


def _footer(slide, num):
    _rect(slide, 0.48, 7.06, 12.37, 0.012, BORDER)
    _textbox(slide, 0.48, 7.10, 10.8, 0.28,
             "ISPTEC · Mineração de Dados · 2.ª PP (2026/2027) · Tema 10 · Felícia Kianda & Wissel Filipe",
             size=8.5, color=MUTED)
    _textbox(slide, 11.9, 7.10, 0.95, 0.28, f"{num:02d}", size=9, color=NAVY,
             bold=True, align=PP_ALIGN.RIGHT)


def _bullets(slide, x, y, w, h, items, size=13.5, gap=6, color=TEXT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = 1.13
        if isinstance(item, tuple):
            lead, rest = item
            r0 = p.add_run()
            r0.text = "▸ " + lead
            r0.font.name = FONT
            r0.font.size = Pt(size)
            r0.font.bold = True
            r0.font.color.rgb = NAVY2
            r1 = p.add_run()
            r1.text = rest
            r1.font.name = FONT
            r1.font.size = Pt(size)
            r1.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = "▸ " + item
            r.font.name = FONT
            r.font.size = Pt(size)
            r.font.color.rgb = color
    return tb


def _box(slide, x, y, w, h, title, lines, accent=TEAL, title_size=12.5, body_size=11.5):
    _rect(slide, x, y, w, h, LIGHT, line=BORDER)
    _rect(slide, x, y, 0.07, h, accent)
    _textbox(slide, x + 0.18, y + 0.10, w - 0.30, 0.30, title, size=title_size,
             color=NAVY, bold=True)
    _textbox(slide, x + 0.18, y + 0.42, w - 0.30, h - 0.50, "\n".join(lines),
             size=body_size, color=TEXT, line_spacing=1.18)


def _figure(slide, name, x, y, max_w, max_h, caption=None, caption_size=9.5):
    path = FIG / name
    iw, ih = Image.open(path).size
    ratio = iw / ih
    w, h = max_w, max_w / ratio
    if h > max_h:
        h, w = max_h, max_h * ratio
    px = x + (max_w - w) / 2
    py = y + (max_h - h) / 2
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(w), Inches(h))
    if caption:
        cap_h = 0.32
        _textbox(slide, x, y + max_h + 0.02, max_w, cap_h, caption,
                 size=caption_size, color=MUTED, italic=True, align=PP_ALIGN.CENTER)
    return pic


def _caption(slide, x, y, w, text):
    _textbox(slide, x, y, w, 0.30, text, size=9.5, color=MUTED,
             italic=True, align=PP_ALIGN.CENTER)


def _table(slide, x, y, w, h, headers, rows, col_widths=None, font_size=11.5,
           highlight_last=False, highlight_row=None):
    nr, nc = len(rows) + 1, len(headers)
    sh = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = sh.table
    if col_widths:
        for j, cw in enumerate(col_widths):
            tbl.columns[j].width = Inches(cw)
    for j, hd in enumerate(headers):
        c = tbl.cell(0, j)
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.margin_left = c.margin_right = Inches(0.08)
        p = c.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = hd
        r.font.name = FONT
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE
    for i, row in enumerate(rows, 1):
        hi = (highlight_last and i == nr - 1) or (highlight_row is not None and i - 1 == highlight_row)
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(0xE3, 0xF3, 0xF0) if hi else (WHITE if i % 2 else LIGHT)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_left = c.margin_right = Inches(0.08)
            p = c.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT
            r.font.size = Pt(font_size)
            r.font.bold = hi
            r.font.color.rgb = NAVY if hi else TEXT
    return sh


def _notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def _new(title, kicker="", num=0):
    s = prs.slides.add_slide(BLANK)
    _header(s, title, kicker)
    _footer(s, num)
    return s


# 1. Capa
s = prs.slides.add_slide(BLANK)
_set_bg(s, NAVY)
_rect(s, 0, 0, 0.22, 7.5, TEAL)
_rect(s, 0.22, 0, 13.113, 0.10, ORANGE)
_rect(s, 0.95, 1.15, 1.7, 0.07, ORANGE)
_textbox(s, 0.95, 1.40, 11.4, 0.40, "ISPTEC  ·  ENGENHARIA INFORMÁTICA  ·  MINERAÇÃO DE DADOS",
         size=13, color=RGBColor(0x9F, 0xC4, 0xD8), bold=True)
_textbox(s, 0.95, 1.95, 11.5, 1.75,
         "Previsão de Vendas e Procura\nComercial", size=40, color=WHITE, bold=True, line_spacing=1.08)
_textbox(s, 0.95, 3.85, 11.4, 0.55,
         "Tema 10 — Corporación Favorita (Equador) · Séries Temporais e Regressão Supervisionada",
         size=16, color=RGBColor(0xE2, 0xEC, 0xF3))
_rect(s, 0.95, 4.70, 11.4, 0.015, RGBColor(0x3A, 0x5B, 0x7A))
_textbox(s, 0.95, 4.95, 11.4, 1.35,
         "2.ª Prova Parcelar (2026/2027)  |  Docente: Professor Bongo Cahisso\n"
         "Estudantes: Felícia Kianda (20221234)  ·  Wissel Filipe (20221490)\n"
         "Trabalho realizado em conjunto · Apresentação: 10–15 minutos",
         size=14, color=RGBColor(0xCF, 0xDD, 0xE9), line_spacing=1.4)
_textbox(s, 0.95, 6.75, 11.4, 0.35,
         "Dados públicos: Kaggle — Store Sales – Time Series Forecasting",
         size=11, color=RGBColor(0x8F, 0xB3, 0xC9), italic=True)
_notes(s, "Apresentar o tema 10, o grupo e o objectivo geral: prever a procura diária e quantificar a incerteza "
          "das previsões, com validação temporal rigorosa sobre dados reais de retalho do Equador.")

# 2. Problema e objectivos
s = _new("1. Problema, objectivos e perguntas analíticas", "Enquadramento", 2)
_bullets(s, 0.55, 1.30, 7.35, 3.45, [
    ("Contexto: ", "cadeia de retalho Corporación Favorita (54 lojas, 33 famílias, Equador)."),
    ("Problema: ", "decisões de reposição e planeamento exigem antecipar a procura diária e conhecer a sua incerteza."),
    ("Unidade original: ", "loja × família × dia; variável-alvo sales (unidades vendidas)."),
    ("Horizonte: ", "7 dias após o histórico (16–22/08/2017), com previsões também por loja × família."),
    ("Pergunta central: ", "um modelo de ML supera uma baseline sazonal simples sem fuga de informação?"),
], size=13.5, gap=10)
_box(s, 8.20, 1.30, 4.55, 1.65, "Objectivo 1 · Prever",
     ["Modelar vendas por família×dia", "Comparar baseline vs. 3 modelos", "Validar em ordem cronológica"], TEAL)
_box(s, 8.20, 3.12, 4.55, 1.65, "Objectivo 2 · Quantificar",
     ["Intervalos conformais de 90%", "Avaliar cobertura e largura", "Analisar erros por família"], ORANGE)
_box(s, 8.20, 4.94, 4.55, 1.65, "Objectivo 3 · Comunicar",
     ["Desagregar para loja×família", "Dashboard Streamlit interativo", "Código e dados reproduzíveis"], NAVY2)
_textbox(s, 0.55, 5.10, 7.35, 1.45,
         "Perguntas analíticas\n"
         "• Quais os padrões sazonais e a concentração de vendas por família?\n"
         "• Promoções e feriados associam-se a variações da procura?\n"
         "• Em que famílias e períodos o modelo falha mais?",
         size=12.5, color=NAVY2, line_spacing=1.25)
_notes(s, "Enfatizar que o problema é de previsão de séries temporais com incerteza, não apenas classificação. "
          "A pergunta de partida é comparar um modelo de machine learning contra uma regra sazonal simples, "
          "com separação temporal honesta.")

# 3. Dados e origem
s = _new("2. Origem, dimensão e licença dos dados", "Dados", 3)
_bullets(s, 0.55, 1.22, 12.2, 1.85, [
    ("Fonte: ", "Kaggle — Store Sales – Time Series Forecasting (Corporación Favorita); acesso em 28/12/2026."),
    ("Dimensão: ", "3.000.888 linhas · 54 lojas · 33 famílias · 2013-01-01 a 2017-08-15 (1.684 datas)."),
    ("7 ficheiros: ", "train, test, stores, oil, holidays_events, transactions, sample_submission (verificação estrutural)."),
    ("Licença: ", "Competition Rules + uso académico/não comercial; hashes SHA-256 verificados; dados não redistribuídos no pacote."),
], size=13, gap=7)
_figure(s, "fig01_serie_total_diaria.png", 0.55, 3.10, 12.2, 3.55,
        "Figura 1 — Série diária total de vendas da cadeia: tendência, sazonalidade anual e picos promocionais/Natal.")
_notes(s, "Mostrar a Figura 1: evolução de 2013 a 2017, picos em Dezembro e quebra/choque em 2016. "
          "Referir que os dados são públicos, anonimizados e de uso académico, pelo que o pacote inclui "
          "instruções de acesso e manifesto com hashes em vez de redistribuir os CSVs.")

# 4. Auditoria
s = _new("3. Auditoria e diagnóstico de qualidade", "Pré-processamento", 4)
_figure(s, "fig04_distribuicao_zeros_inflacao.png", 0.55, 1.22, 12.2, 3.30,
        "Figura 4 — Distribuição de vendas e inflação de zeros ao nível loja × família × dia.")
_box(s, 0.55, 4.88, 3.92, 1.85, "Integridade",
     ["0 ausentes no alvo; 0 duplicados", "7/7 SHA-256 verificados", "100% da grelha completa"], TEAL)
_box(s, 4.70, 4.88, 3.92, 1.85, "Particularidades",
     ["939.130 zeros (31,30%)", "Skewness 7,36; máx. 124.717", "462.113 vendas fracionárias"], ORANGE)
_box(s, 8.85, 4.88, 3.92, 1.85, "Lacunas justificadas",
     ["4 Natais ausentes = lojas fechadas", "oil.csv: 43 valores ausentes", "6 datas sem transacções"], NAVY2)
_notes(s, "A auditoria demonstra rigor: não se eliminam registos sem justificação. "
          "Os 4 Natais ausentes correspondem a encerramento; os zeros são procura real (não erro) e "
          "a forte assimetria justifica MAE/RMSE/WAPE em vez de MAPE.")

# 5. Preparação e EDA 1
s = _new("4. Preparação e EDA: sazonalidade e concentração", "Análise exploratória", 5)
_figure(s, "fig02_sazonalidade_semanal_mensal.png", 0.55, 1.25, 7.15, 3.15,
        "Figura 2 — Padrão semanal e mensal (índice base 100).")
_figure(s, "fig03_top_familias_pareto.png", 7.95, 1.25, 4.82, 3.15,
        "Figura 3 — Pareto de vendas por família.")
_box(s, 0.55, 4.85, 6.00, 1.90, "Preparação (script 02)",
     ["Agregação: loja×família×dia → família×dia (55.704 linhas).",
      "4 Natais completados como zero; oil por ffill + mediana; feriados por locale/transferred.",
      "Sem leakage: covariates futuros conhecidos; lags/rolling com shift ≥ 7 dias."], TEAL, body_size=11)
_box(s, 6.78, 4.85, 5.99, 1.90, "Evidências EDA",
     ["Domingo +29,4% vs. quinta −20,8%; Dezembro índice 126,2 (máx.), Fevereiro 89,3.",
      "Autocorrelação lag_7 = 0,833 → justifica a baseline sazonal-7.",
      "Top 5 famílias = 78,72% das vendas; GROCERY I = 31,99%."], ORANGE, body_size=11)
_notes(s, "A agregação reduz a intermitência de 31,30% para 14,72% de zeros, mantendo o modelo validado "
          "ao nível família. A autocorrelação a 7 dias e a concentração em poucas famílias motivam "
          "tanto a baseline sazonal como a importância da variável family.")

# 6. EDA 2
s = _new("5. EDA: promoções, feriados e choques externos", "Análise exploratória", 6)
_figure(s, "fig05_promocoes_e_vendas.png", 0.55, 1.25, 5.95, 2.80,
        "Figura 5 — Promoções e volume de vendas.")
_figure(s, "fig06_feriados_e_terramoto.png", 6.82, 1.25, 5.95, 2.80,
        "Figura 6 — Feriados e terramoto de 2016.")
_box(s, 0.55, 4.55, 6.00, 2.20, "Promoções e covariáveis",
     ["Lift associativo mediano: +43,8%; 32/32 famílias com lift positivo.",
      "Correlação de Spearman: vendas vs. promoções 0,702; vs. transacções 0,734; vs. petróleo −0,605.",
      "Promoções são incluídas como atributo (valor e lags), sem uso de informação futura."], TEAL, body_size=11)
_box(s, 6.78, 4.55, 5.99, 2.20, "Feriados e choque sísmico",
     ["Feriados nacionais/regionais/locais e transferred codificados por escala.",
      "Terramoto de 16/04/2016: +42,0% na primeira semana, regressão próxima da média nas 4 semanas seguintes.",
      "Picos reais de procura não são removidos como outliers; documentados como limitação."], ORANGE, body_size=11)
_notes(s, "As promoções têm associação forte e consistente com vendas. O terramoto de Manabi (2016) "
          "produz um pico de compras de emergência seguido de normalização; a janela inclui também o Dia da Mãe, "
          "pelo que o efeito não é atribuído apenas ao sismo.")

# 7. Metodologia
s = _new("6. Metodologia e validação temporal", "Modelação", 7)
_figure(s, "fig09_esquema_validacao_temporal.png", 0.55, 1.30, 6.45, 5.35,
        "Figura 9 — Esquema de separação temporal e origem das features (t−7).")
_bullets(s, 7.25, 1.35, 5.55, 5.20, [
    ("Sem embaralhamento: ", "treino ≤ 31/12/2016 (47.091), calibração 07/01–30/04/2017 (3.762), teste 08/05–15/08/2017 (3.300)."),
    ("Anti-leakage: ", "para alvo em t, todas as features usam vendas apenas até t−7; janela de calibração anterior ao teste."),
    ("Seleção: ", "walk-forward com 5 folds expansivos e embargo de 7 dias, apenas em dados ≤ 2016-12-31."),
    ("Baseline: ", "sazonal-7 (mesmo dia da semana anterior) e média móvel 28 dias."),
    ("Candidatos: ", "Ridge, RandomForest (múltiplas configurações) e HistGradientBoosting."),
    ("Métricas: ", "MAE, RMSE, R² e WAPE (robusto a zeros); semente 42."),
], size=12.5, gap=10)
_notes(s, "A separação cronológica é o ponto crítico contra data leakage: os rótulos de calibração "
          "só ficam conhecidos depois do treino e o teste depois da calibração. A selecção de hiperparâmetros "
          "não usa o teste; o teste serve apenas para avaliação final.")

# 8. Experimentação
s = _new("7. Experimentação e selecção de hiperparâmetros", "Modelação", 8)
_figure(s, "fig10_cv_validacao_walkforward.png", 0.55, 1.25, 12.2, 3.35,
        "Figura 10 — RMSE por fold na validação walk-forward (5 janelas expansivas).")
_box(s, 0.55, 5.05, 6.00, 1.72, "Melhor configuração · RandomForest_C1",
     ["max_depth=18, min_samples_leaf=10, max_features=0,6, n_estimators=200",
      "Menor RMSE média nas 5 folds: 10.549 (OOF RMSE 11.288; WAPE 10,79%)."], TEAL, body_size=11)
_box(s, 6.78, 5.02, 5.99, 1.72, "Comparação em CV (RMSE média)",
     ["RandomForest 10.549  <  HistGradientBoosting 10.679  <  Ridge 13.055",
      "Baseline sazonal OOF: RMSE 14.665 · WAPE 15,73%."], ORANGE, body_size=11)
_notes(s, "Foram avaliadas múltiplas configurações por modelo em 5 folds. O RandomForest_C1 venceu por "
          "margem pequena sobre o HistGradientBoosting, mas de forma consistente; o Ridge linear fica claramente "
          "atrás, confirmando não-linearidade e interacções na procura.")

# 9. Resultados teste
s = _new("8. Resultados no teste temporal (100 dias)", "Avaliação", 9)
_table(s, 0.55, 1.22, 12.22, 1.90,
       ["Modelo", "MAE", "RMSE", "R²", "WAPE", "Seleccionado"],
       [["Baseline_Sazonal_7", "3.289,81", "10.740,44", "0,965", "12,75%", "—"],
        ["Ridge", "2.868,71", "9.081,51", "0,975", "11,12%", "Não"],
        ["HistGradientBoosting", "1.964,50", "6.121,27", "0,989", "7,61%", "Não"],
        ["RandomForest (seleccionado)", "1.843,12", "5.759,01", "0,990", "7,14%", "Sim"]],
       col_widths=[4.22, 1.55, 1.65, 1.20, 1.45, 2.15], font_size=12, highlight_last=True)
_figure(s, "fig11_comparacao_metricas_teste.png", 0.55, 3.32, 12.2, 3.35,
        "Figura 11 — Comparação das métricas no teste temporal (MAE, RMSE, WAPE).")
_notes(s, "No holdout de 3.300 observações, o RandomForest reduz o RMSE em 46,38% e o WAPE em 43,97% "
          "face à baseline sazonal, com R² = 0,990. O bootstrap por bloco de data dá IC 95% "
          "[−6.696 ; −3.467] para a diferença de RMSE, confirmando uma melhoria robusta.")

# 10. Previsões e incerteza
s = _new("9. Qualidade das previsões e incerteza", "Resultados", 10)
_figure(s, "fig12_reais_vs_previstos.png", 0.55, 1.22, 6.00, 4.40,
        "Figura 12 — Valores observados vs. previstos no teste.")
_figure(s, "fig13_intervalos_conformais.png", 6.78, 1.22, 6.00, 4.40,
        "Figura 13 — Intervalos conformais de 90% por família.")
_box(s, 0.55, 6.00, 12.22, 0.82, "Resultados-chave",
     ["Ganho vs. baseline em 30/33 famílias · Bootstrap IC 95% da diferença de RMSE: [−6.696 ; −3.467] · "
      "Cobertura conformal 90%: 94,18% global (largura mediana 960,24)."],
     TEAL, title_size=11.5, body_size=11)
_notes(s, "A Figura 12 mostra aderência estreita no total diário; a Figura 13 ilustra os intervalos "
          "conformais calibrados por família nos resíduos de calibração. A cobertura empírica de 94,18% "
          "é conservadora e aceitável para nível nominal de 90%; o intervalo global sub-cobria o quartil "
          "de maior volume (65,5%), pelo que se escolheu o por família.")

# 11. Interpretação
s = _new("10. Interpretação, importância de atributos e erros", "Discussão", 11)
_figure(s, "fig15_importancia_permutacao.png", 0.55, 1.25, 7.10, 3.95,
        "Figura 15 — Importância de atributos por permutação (ΔRMSE médio).")
_box(s, 7.88, 1.25, 4.89, 2.45, "Atributos dominantes",
     ["family (70.709) e lag_7 (32.362) explicam a maior parte do ganho.",
      "rmean_28 (2.193), lag_14 (1.768), day (1.704) complementam nível e calendário.",
      "Coerente com retalho: categoria + comportamento recente/semanal."], TEAL, body_size=11)
_box(s, 7.88, 3.90, 4.89, 2.65, "Análise de erros",
     ["Melhores ganhos: GROCERY I (−53,7%), DELI (−53,6%), MEATS (−53,2%).",
      "Piores: SCHOOL AND OFFICE SUPPLIES (+12,9% vs. baseline), BOOKS (+5,1%).",
      "Com promoção WAPE 7,13%; sem promoção 8,19% — melhora em ambos.",
      "Stress test terramoto (F3): mesmo choque não modelado."], ORANGE, body_size=10.5)
_box(s, 0.55, 5.68, 7.10, 1.05, "Nota sobre as métricas",
     ["Famílias intermitentes/de baixo volume mantêm erro relativo elevado; MAPE é inadequado com zeros, usando-se WAPE e sMAPE."],
     NAVY2, title_size=11.5, body_size=10.5)
_notes(s, "A importância por permutação confirma que o modelo aprende sazonalidade semanal e nível por "
          "família, em vez de memorizar ruído. Discutir honestamente as 3 famílias onde a baseline vence "
          "e o efeito de choques externos não modelados.")

# 12. Granularidade loja x familia
s = _new("11. Granularidade loja × família × dia", "Desagregação", 12)
_figure(s, "fig16_previsoes_futuras.png", 0.55, 1.25, 6.65, 4.80,
        "Figura 16 — Previsões futuras agregadas (7 dias) e intervalos.")
_bullets(s, 7.45, 1.30, 5.35, 2.40, [
    ("Exigência do enunciado: ", "previsão por loja × família × dia para 16–22/08/2017."),
    ("Reconciliação hierárquica: ", "a previsão validada da família é repartida pela participação histórica de cada loja (29 dias até t−7, sem leakage)."),
    ("Saída: ", "12.474 linhas = 54 lojas × 33 famílias × 7 dias."),
    ("Exactidão: ", "soma por família igual à previsão base (erro máx. 2,91×10⁻¹¹)."),
], size=12.5, gap=9)
_table(s, 7.45, 3.90, 5.35, 1.65,
       ["Abordagem (holdout loja×família)", "WAPE", "R²"],
       [["Desagregação hierárquica", "16,37%", "0,956"],
        ["Baseline lag7 loja-família", "23,63%", "0,870"],
        ["Partição uniforme 1/54", "51,39%", "0,648"]],
       col_widths=[3.25, 1.05, 1.05], font_size=11, highlight_last=False, highlight_row=0)
_textbox(s, 7.45, 5.72, 5.35, 0.90,
         "Limitação: não modela promoções/choques por loja; intervalos por loja são alocados "
         "proporcionalmente (não calibração conformal ao nível loja-família).",
         size=10.5, color=MUTED, italic=True)
_notes(s, "Explicar por que não se treinou um modelo directo por loja×família (54× observações e re-treino) "
          "e como a reconciliação preserva exactamente os resultados validados ao nível família. "
          "Mostrar a comparação WAPE 16,37% vs. 23,63% e 51,39%.")

# 13. Dashboard e reprodutibilidade
s = _new("12. Dashboard, artefactos e reprodutibilidade", "Demonstração", 13)
_bullets(s, 0.55, 1.30, 6.20, 5.35, [
    ("Dashboard Streamlit (6 secções): ", "Visão geral; Análise das vendas; Produtos e lojas; Padrões temporais; Previsões e incerteza; Avaliação e conclusões."),
    ("Interactividade: ", "filtros por família, período, loja e granularidade; KPIs, comparativo observado vs. previsto, intervalos e previsão futura."),
    ("Demonstração: ", "python -m streamlit run codigo/dashboard/app.py"),
    ("Pipeline: ", "scripts 01→06; semente 42; requirements.txt com versões compatíveis."),
    ("Artefactos: ", "16 figuras, 28 tabelas, 4 JSONs de resumo, modelo joblib, previsões teste e futuras."),
], size=12.5, gap=12)
secs = [("01", "Visão geral"), ("02", "Análise das vendas"),
        ("03", "Produtos e lojas"), ("04", "Padrões temporais"),
        ("05", "Previsões e incerteza"), ("06", "Avaliação e conclusões")]
for i, (n, label) in enumerate(secs):
    col, row = i % 2, i // 2
    x, y = 7.05 + col * 2.95, 1.35 + row * 1.15
    _rect(s, x, y, 2.75, 0.95, LIGHT, line=BORDER)
    _rect(s, x, y, 0.55, 0.95, TEAL if col == 0 else NAVY2)
    _textbox(s, x, y + 0.28, 0.55, 0.40, n, size=13, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    _textbox(s, x + 0.68, y + 0.25, 1.98, 0.50, label, size=11.5, color=NAVY, bold=True,
             anchor=MSO_ANCHOR.MIDDLE)
_box(s, 7.05, 4.90, 5.70, 1.75, "Estrutura do pacote único",
     ["Relatorio.pdf · apresentacao.pptx · README.md · requirements.txt",
      "codigo/ (scripts, src, dashboard) · dados_ou_instrucoes/ · resultados/"], NAVY2, body_size=11)
_notes(s, "Demonstrar o dashboard ao vivo a partir do pacote entregue, percorrendo as 6 secções e "
          "aplicando um filtro de família e de previsão futura. Referir a ordem de execução no README.")

# 14. Limitações, ética, IA
s = _new("13. Limitações, ética e registo de IA", "Rigor e transparência", 14)
_box(s, 0.55, 1.30, 6.00, 2.70, "Limitações técnicas",
     ["Horizonte avaliado de 7 dias; desempenho pode degradar em horizontes maiores.",
      "Modelo agregado por família-dia; desagregação assume estabilidade relativa entre lojas.",
      "Choques externos (terramoto, políticas locais) e clima/stock/preço não modelados.",
      "Famílias intermitentes com erro relativo alto; MAPE inadequado com zeros."], ORANGE, body_size=11)
_box(s, 6.78, 1.30, 5.99, 2.70, "Ética, privacidade e uso",
     ["Dados públicos anonimizados; sem dados pessoais ou sensíveis.",
      "Licença Kaggle respeitada: uso académico/não comercial; não redistribuídos.",
      "Protótipo académico — não usar para decisão operacional sem monitorização, re-treino e validação.",
      "Resultados negativos e incertezas declarados no relatório."], TEAL, body_size=11)
_box(s, 0.55, 4.25, 12.22, 2.45, "Contribuição dos integrantes e uso de IA generativa",
     ["Autoria conjunta: Felícia Kianda (20221234) e Wissel Filipe (20221490) — todas as fases realizadas em conjunto, sem repartição formal registada.",
      "Ferramenta de IA: ChatGPT — apoio à compreensão de conceitos, revisão, organização de conteúdos e documentação.",
      "Verificação: todas as sugestões foram analisadas e validadas pelos estudantes via código, dados, testes e resultados efectivamente obtidos; a IA não substitui autoria, implementação nem responsabilidade."],
     NAVY2, body_size=11.5)
_notes(s, "Cobrir o ponto 7.6 do enunciado: contribuição e uso de IA. Ser transparente sobre as limitações "
          "e deixar claro que o sistema é um protótipo académico, preparado para questionamento do docente.")

# 15. Conclusão
s = prs.slides.add_slide(BLANK)
_set_bg(s, NAVY)
_rect(s, 0, 0, 13.333, 0.10, ORANGE)
_rect(s, 0.95, 0.80, 1.5, 0.06, TEAL)
_textbox(s, 0.95, 1.02, 11.5, 0.60, "14. Conclusões e próximos passos", size=28, color=WHITE, bold=True)
_bullets(s, 0.95, 1.90, 11.4, 3.35, [
    ("Pipeline completo: ", "auditoria → limpeza → EDA → modelação → validação temporal → incerteza → desagregação → comunicação."),
    ("Modelo validado: ", "RandomForest_C1 supera a baseline sazonal (WAPE 7,14% vs. 12,75%; RMSE −46,38%; R² 0,990)."),
    ("Incerteza quantificada: ", "intervalos conformais por família com cobertura empírica 94,18% (nominal 90%)."),
    ("Entrega completa: ", "relatório, código reproduzível, dashboard e previsões futuras reconciliadas para 54 lojas × 33 famílias × 7 dias."),
], size=14, gap=12, color=RGBColor(0xE6, 0xEF, 0xF6))
for i, item in enumerate([
    "Modelos dedicados por loja / família",
    "Variáveis exógenas locais (clima, stock, preço)",
    "Backtesting contínuo e re-treino",
]):
    x = 0.95 + i * 3.90
    _rect(s, x, 5.40, 3.65, 0.85, NAVY2)
    _rect(s, x, 5.40, 0.07, 0.85, ORANGE)
    _textbox(s, x + 0.20, 5.58, 3.30, 0.52, item, size=12, color=WHITE, bold=True)
_textbox(s, 0.95, 6.60, 11.4, 0.50, "Obrigado pela atenção · Perguntas?",
         size=20, color=ORANGE, bold=True)
_notes(s, "Fechar com os resultados concretos e convidar a perguntas. Estar pronto a explicar qualquer "
          "etapa do código, métrica, gráfico ou decisão metodológica, incluindo a reconciliação hierárquica "
          "e os intervalos conformais.")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("GERADO:", OUT, "slides:", len(prs.slides), "bytes:", OUT.stat().st_size)
