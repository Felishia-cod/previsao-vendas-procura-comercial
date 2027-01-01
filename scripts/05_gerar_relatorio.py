# -*- coding: utf-8 -*-
import os
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, Preformatted
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

base = Path(__file__).resolve().parent.parent
out = base / "entrega" / "Grupo_FeliciaKianda_WisselFilipe_Tema10" / "Relatorio.pdf"
out.parent.mkdir(parents=True, exist_ok=True)

def _candidate_font_dirs():
    dirs = []
    windir = os.environ.get("WINDIR")
    if windir:
        dirs.append(Path(windir) / "Fonts")
    dirs.extend([
        Path("/usr/share/fonts/truetype/msttcorefonts"),
        Path("/usr/share/fonts/truetype/liberation"),
        Path("/usr/share/fonts"),
        Path("/Library/Fonts"),
        Path.home() / "Library" / "Fonts",
    ])
    return [d for d in dirs if d.is_dir()]


def _configure_fonts():
    fallback = ('Helvetica', 'Helvetica-Bold', 'Helvetica-Oblique', 'Helvetica-BoldOblique')
    arial_files = ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf")
    for font_dir in _candidate_font_dirs():
        if all((font_dir / name).is_file() for name in arial_files):
            for style_name, file_name in zip(('Arial', 'Arial-Bold', 'Arial-Italic', 'Arial-BoldItalic'), arial_files):
                pdfmetrics.registerFont(TTFont(style_name, str(font_dir / file_name)))
            return ('Arial', 'Arial-Bold', 'Arial-Italic', 'Arial-BoldItalic')
    return fallback


FONT_REGULAR, FONT_BOLD, FONT_ITALIC, FONT_BOLD_ITALIC = _configure_fonts()

styles = {
    'PT': ParagraphStyle('PT', fontName=FONT_REGULAR, fontSize=10, leading=13, alignment=TA_JUSTIFY, spaceAfter=6),
    'PTSmall': ParagraphStyle('PTSmall', fontName=FONT_REGULAR, fontSize=9, leading=11, alignment=TA_JUSTIFY, spaceAfter=4),
    'PTCenter': ParagraphStyle('PTCenter', fontName=FONT_REGULAR, fontSize=10, leading=13, alignment=TA_CENTER, spaceAfter=6),
    'TitleCover': ParagraphStyle('TitleCover', fontName=FONT_BOLD, fontSize=18, leading=22, alignment=TA_CENTER, spaceAfter=12, textColor=colors.HexColor('#1a3a5c')),
    'SubCover': ParagraphStyle('SubCover', fontName=FONT_REGULAR, fontSize=12, leading=15, alignment=TA_CENTER, spaceAfter=8, textColor=colors.HexColor('#333333')),
    'H1': ParagraphStyle('H1', fontName=FONT_BOLD, fontSize=13, leading=16, spaceBefore=8, spaceAfter=6, textColor=colors.HexColor('#1a3a5c')),
    'H2': ParagraphStyle('H2', fontName=FONT_BOLD, fontSize=11, leading=14, spaceBefore=6, spaceAfter=4, textColor=colors.HexColor('#1a3a5c')),
    'Caption': ParagraphStyle('Caption', fontName=FONT_ITALIC, fontSize=8.5, leading=10, alignment=TA_CENTER, spaceAfter=8, textColor=colors.HexColor('#333333')),
    'Cell': ParagraphStyle('Cell', fontName=FONT_REGULAR, fontSize=8.5, leading=10),
    'CellHdr': ParagraphStyle('CellHdr', fontName=FONT_BOLD, fontSize=8.5, leading=10, textColor=colors.white),
    'CellSmall': ParagraphStyle('CellSmall', fontName=FONT_REGULAR, fontSize=7.5, leading=9),
    'Code': ParagraphStyle('Code', fontName='Courier', fontSize=7.5, leading=9, backColor=colors.HexColor('#f7f7f7'), borderPadding=4),
}

def P(txt, style='PT'):
    return Paragraph(txt, styles[style])

def bullet(items, style='PT'):
    return [Paragraph(f"• {it}", styles[style]) for it in items]

def make_table(headers, rows, col_widths=None, small=False, repeat=True):
    hs, cs = 'CellHdr', ('CellSmall' if small else 'Cell')
    data = [[Paragraph(str(h), styles[hs]) for h in headers]]
    for r in rows:
        data.append([Paragraph(str(c), styles[cs]) for c in r])
    t = Table(data, colWidths=col_widths, repeatRows=1 if repeat else 0)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a3a5c')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f2f6fa')]),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('INNERGRID', (0,0), (-1,-1), 0.25, colors.HexColor('#999999')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#1a3a5c')),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 3),
        ('RIGHTPADDING', (0,0), (-1,-1), 3),
    ]))
    return t

def fig(path, caption, max_width=16*cm, max_height=9*cm):
    p = base / path
    if not p.exists():
        return [P(f"[Figura não encontrada: {path}]", 'Caption')]
    img = ImageReader(str(p))
    iw, ih = img.getSize()
    scale = min(max_width/iw, max_height/ih, 1.0)
    return [Image(str(p), width=iw*scale, height=ih*scale), P(caption, 'Caption')]

story = []
# Capa
story += [Spacer(1, 2.2*cm), P("INSTITUTO SUPERIOR POLITÉCNICO DE TECNOLOGIAS E CIÊNCIAS (ISPTEC)", 'SubCover'),
          P("Engenharia Informática — Mineração de Dados", 'SubCover'), Spacer(1, 0.5*cm),
          P("PROJECTO DE AVALIAÇÃO — 2.ª PROVA PARCELAR", 'SubCover'), Spacer(1, 0.8*cm),
          P("Previsão de Vendas e Procura Comercial<br/>na Corporación Favorita (Equador)", 'TitleCover'),
          Spacer(1, 0.4*cm), P("Tema 10 — Séries Temporais / Regressão Supervisionada", 'SubCover'), Spacer(1, 1.2*cm),
          P("<b>Estudantes:</b> Felícia Kianda (20221234) | Wissel Filipe (20221490)", 'PTCenter'),
          P("<b>Docente:</b> Professor Bongo Cahisso", 'PTCenter'),
          P("<b>Unidade Curricular:</b> Mineração de Dados", 'PTCenter'),
          P("<b>Ano lectivo:</b> 2026/2027", 'PTCenter'),
          P("<b>Data:</b> 30/12/2026", 'PTCenter'), Spacer(1, 1.2*cm),
          P("<i>Relatório técnico elaborado com base nos dados públicos do Kaggle (Store Sales – Time Series Forecasting, Corporación Favorita). Sistema com finalidade académica; não destinado a decisão operacional real.</i>", 'PTSmall'),
          PageBreak()]

# Resumo
story.append(P("Resumo", 'H1'))
story.append(P(
    "Este projecto aplica técnicas de Mineração de Dados e Aprendizagem Automática à previsão de vendas diárias da cadeia de retalho Corporación Favorita (Equador). "
    "Foram utilizados dados públicos do Kaggle (<i>Store Sales – Time Series Forecasting</i>), com 3.000.888 registos ao nível loja-família-dia (2013-01-01 a 2017-08-15; 54 lojas; 33 famílias). "
    "A auditoria confirmou ausência de duplicados e de valores em falta no alvo, identificando 4 datas de Natal ausentes na grelha, 31,30% de zeros ao nível loja-família e forte assimetria (skewness 7,36). "
    "Na preparação, o calendário foi completado apenas para os 4 Natais (sales=0, closure_imputed_flag=1), as datas foram convertidas, e os dados foram agregados por família-dia; variáveis exógenas (petróleo/feriados/transacções) foram tratadas sem fuga de informação. "
    "A EDA evidenciou tendência crescente, sazonalidade semanal/mensal, concentração de vendas (top 5 famílias = 78,72%) e efeito de promoções/feriados. "
    "A modelação usou horizonte de 7 dias e validação walk-forward com embargo de 7 dias. Foram comparadas 2 baselines e 3 modelos supervisionados (Ridge, Random Forest, HistGradientBoosting). "
    "O modelo seleccionado (Random Forest) obteve no teste temporal interno (2017-05-08 a 2017-08-15; n=3.300) MAE=1.843, RMSE=5.759, R²=0,990 e WAPE=7,14%, reduzindo o RMSE em 46,4% face à baseline sazonal (RMSE=10.740; WAPE=12,75%). "
    "Foram estimados intervalos conformais de 90% por família (cobertura global 94,18%). "
    "Para responder à granularidade loja × família exigida pelo enunciado sem substituir o modelo validado, as previsões foram desagregadas para 54 lojas × 33 famílias × 7 dias (12.474 previsões futuras) pela participação histórica de cada loja nos 29 dias até à origem (t−35 a t−7), com reconciliação exacta; no holdout loja-família (178.200 observações) obteve-se WAPE=16,37% e R²=0,956, superando a baseline lag7 (WAPE=23,63%). "
    "O modelo é útil como protótipo de apoio ao planeamento, com limitações em choques externos e famílias intermitentes.", 'PT'))
story.append(P("<b>Palavras-chave:</b> previsão de vendas, séries temporais, mineração de dados, Random Forest, walk-forward, Corporación Favorita.", 'PT'))

# 1
story.append(P("1. Introdução e definição do problema", 'H1'))
story.append(P(
    "A Corporación Favorita é uma cadeia de supermercados do Equador. A empresa regista vendas diárias por loja e família de produto, mas precisa de antecipar a procura futura para planear reposição, stock e operações. "
    "Sem previsão, ocorrem dois riscos: ruptura (falta de produto) e excesso (desperdício/custo). "
    "O problema deste projecto é: <b>usar dados históricos para prever as vendas futuras (sales) por família de produto e avaliar a qualidade e a incerteza dessas previsões</b>.", 'PT'))
story.append(P(
    "A variável-alvo é <b>sales</b>. O problema é formulado como regressão supervisionada em série temporal, com horizonte operacional de 7 dias. "
    "Os dados são públicos (Kaggle — Store Sales Time Series Forecasting) e foram usados para fins académicos.", 'PT'))

# 2
story.append(P("2. Objectivos e perguntas analíticas", 'H1'))
story.append(P("<b>Objectivo geral:</b> desenvolver e comparar modelos de previsão de vendas por família de produto, avaliando erro, estabilidade temporal e incerteza.", 'PT'))
story.append(P("<b>Objectivos específicos:</b>", 'PT'))
story += bullet([
    "Auditar a qualidade dos dados (tipos, ausentes, duplicados, inconsistências, outliers).",
    "Preparar os dados para modelação temporal sem data leakage.",
    "Realizar EDA para identificar tendência, sazonalidade e factores associados às vendas.",
    "Construir baseline e comparar com pelo menos dois modelos supervisionados.",
    "Avaliar com MAE, RMSE, R², WAPE e sMAPE, respeitando a ordem cronológica.",
    "Quantificar incerteza com intervalos conformais e discutir limitações."
])
story.append(P("<b>Perguntas analíticas:</b>", 'PT'))
story += bullet([
    "Como as vendas variam ao longo do tempo (tendência/sazonalidade semanal e mensal)?",
    "Quais famílias/lojas concentram as vendas?",
    "As promoções e feriados estão associados a variações na procura?",
    "Qual modelo prevê melhor e com que erro no teste temporal?",
    "Em que famílias/períodos o modelo falha mais e qual a incerteza das previsões?"
])

# 3
story.append(P("3. Descrição e origem dos dados", 'H1'))
story.append(P("<b>Fonte:</b> Kaggle — <i>Store Sales – Time Series Forecasting</i> (Corporación Favorita). URL: https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data (acesso em 28/12/2026).", 'PT'))
story.append(P("<b>Unidade original:</b> loja × família × dia. <b>Unidade de modelação:</b> família × dia (soma das 54 lojas). <b>Variável-alvo:</b> sales.", 'PT'))
files_rows = [
    ["train.csv","3.000.888","6","0","0","2013-01-01","2017-08-15","1.684"],
    ["test.csv","28.512","5","0","0","2017-08-16","2017-08-31","16"],
    ["stores.csv","54","5","0","0","—","—","—"],
    ["transactions.csv","83.488","3","0","0","2013-01-01","2017-08-15","1.682"],
    ["holidays_events.csv","350","6","0","0","2012-03-02","2017-12-26","312"],
    ["oil.csv","1.218","2","43","0","2013-01-01","2017-08-31","1.218"],
    ["sample_submission.csv","28.512","2","0","0","—","—","—"],
]
story.append(make_table(["Ficheiro","Linhas","Colunas","Ausentes","Duplicados","Data mín.","Data máx.","Datas distintas"], files_rows, col_widths=[2.7*cm,1.6*cm,1.2*cm,1.3*cm,1.5*cm,1.8*cm,1.8*cm,1.5*cm], small=True))
story.append(P("Tabela 1 — Resumo dos ficheiros (auditoria_resumo.json / auditoria_ficheiros.csv).", 'Caption'))
vars_rows = [
    ["date","Data","Dia da observação."],
    ["store_nbr","Categórico/numérico","Identificador da loja (1–54)."],
    ["family","Categórica","Família de produto (33 categorias)."],
    ["sales","Numérico (alvo)","Vendas da combinação loja-família-dia (train) / agregadas por família-dia na modelação."],
    ["onpromotion","Inteiro","N.º de itens em promoção."],
    ["oil.dcoilwtico","Numérico","Preço diário do petróleo WTI (exógeno)."],
    ["transactions","Inteiro","Transacções por loja-dia."],
    ["holidays/events","Categóricas/bool","Tipo, âmbito, local, descrição, transferred."]
]
story.append(make_table(["Variável","Tipo","Descrição"], vars_rows, col_widths=[3.5*cm,2.8*cm,9.9*cm]))
story.append(P("Tabela 2 — Dicionário das variáveis principais.", 'Caption'))

# 4
story.append(P("4. Auditoria e preparação dos dados", 'H1'))
story.append(P("<b>4.1 Auditoria (concluída)</b>", 'H2'))
story.append(P("Execução: <i>scripts/01_auditoria.py</i> (28/12/2026, 21,9 s; Python 3.14.4; pandas 2.3.3; seed=42). Resultados em <i>analises/auditoria_resumo.json</i>.", 'PT'))
story += bullet([
    "<b>Dimensão:</b> 3.000.888 linhas; 54 lojas; 33 famílias; 1.782 combinações loja-família por dia; 1.684 datas observadas (1.688 dias de calendário).",
    "<b>Ausentes:</b> 0 no train/test/stores/transactions/holidays; 43 em oil.dcoilwtico.",
    "<b>Duplicados:</b> 0 exactos e 0 por chave (date, store_nbr, family) em todos os ficheiros.",
    "<b>Tipos:</b> date convertido para datetime; id/store_nbr/onpromotion inteiros; sales float64.",
    "<b>Datas ausentes na grelha:</b> 2013-12-25, 2014-12-25, 2015-12-25, 2016-12-25 (Natais; ausência simultânea de 54×33 combinações).",
    "<b>Alvo (sales):</b> zeros=939.130 (31,30%); negativos=0; fraccionários=462.113; média=357,78; mediana=11; desvio-padrão=1.102; máximo=124.717; skewness=7,36; p99,9=12.076,23.",
    "<b>Transacções:</b> datas ausentes incluem os 4 Natais + 2016-01-01 e 2016-01-03 (6 datas).",
    "<b>Feriados:</b> 350 registos; 12 transferidos; 31 datas com múltiplos registos; sem locais/regionais sem correspondência de loja."
])
story.append(P("<b>4.2 Pré-processamento (decisões justificadas)</b>", 'H2'))
story.append(P("Execução: <i>scripts/02_limpeza_dados.py</i> (10,5 s). Registo: <i>analises/tabelas/limpeza_decisoes.csv</i>.", 'PT'))
clean_rows = [
    ["Tipos/datas","Converter date para datetime; ordenar; validar chaves.","Permite cálculo correcto de lags e splits temporais.","3.000.888"],
    ["Duplicados/ausentes (train)","Não remover/imputar (0 duplicados; 0 ausentes).","Chave única e alvo completo; nada a inventar.","0"],
    ["4 Natais ausentes","Completar calendário com sales=0, onpromotion=0, closure_imputed_flag=1.","Ausência real de operação no Natal; mantém continuidade semanal; não apaga observados.","132 (família-dia)"],
    ["Vendas zero","Conservar.","Zero é observação válida (procura intermitente/sem venda).","939.130"],
    ["Outliers/picos","Não remover; tratar na modelação/avaliação.","Picos correspondem a promoções/eventos reais.","—"],
    ["Petróleo nulos/fins-de-semana","Forward-fill até origem t−7; idade da cotação; mediana só dentro do Pipeline.","Evita usar cotação futura (data leakage).","529 datas calendário"],
    ["Feriados transferidos/locais","Ignorar transferred=True; distinguir Work Day/eventos; fracção de lojas afectadas.","Evita marcar dia transferido como feriado efectivo.","12"],
    ["Escalas entre famílias","Agregar por família-dia; normalizar alvo/lags pela média de treino da família (por fold).","Comparabilidade entre famílias; sem leakage de escala.","55.704"],
    ["test.csv sem sales","Usar apenas para covariáveis futuras; métricas em teste interno com sales reais.","test.csv não permite calcular MAE/RMSE.","28.512"]
]
story.append(make_table(["Problema","Decisão","Justificação","Registos"], clean_rows, col_widths=[2.6*cm,3.8*cm,7.2*cm,1.6*cm], small=True))
story.append(P("Tabela 3 — Decisões de preparação (limpeza_decisoes.csv).", 'Caption'))
story.append(P(
    "Painel final: 55.704 linhas (família×dia), 1.688 dias. Zeros no painel agregado: 8.201 (14,72%). "
    "Ausentes finais: 231 (transactions_total=198 em 6 dias sem registo, com flag; oil_price_ffill=33 no início). <b>sales sem ausentes</b>.", 'PT'))

# 5
story.append(P("5. Análise exploratória (EDA)", 'H1'))
story.append(P("Execução: <i>scripts/03_analise_exploratoria.py</i>. Figuras em <i>analises/figuras/</i>; tabelas em <i>analises/tabelas/</i>.", 'PT'))
story.extend(fig("analises/figuras/fig01_serie_total_diaria.png", "Figura 1 — Série temporal das vendas totais diárias."))
story.append(P("Observa-se tendência de crescimento 2013–2017, com oscilações semanais e picos; série não estacionária, justificando lags/diferenças.", 'PT'))
story.extend(fig("analises/figuras/fig02_sazonalidade_semanal_mensal.png", "Figura 2 — Sazonalidade semanal e mensal."))
story.append(P("Fins-de-semana têm maior volume; Dezembro é o mês mais forte (índice 126,2; base 100) e Fevereiro o mais baixo (89,3), suportando atributos de calendário e baseline sazonal-7.", 'PT'))
story.extend(fig("analises/figuras/fig03_top_familias_pareto.png", "Figura 3 — Pareto de vendas por família."))
story.append(P("GROCERY I (31,99%), BEVERAGES (20,21%) e PRODUCE (11,43%) lideram; top 5 = 78,72% das vendas. Há forte heterogeneidade entre famílias.", 'PT'))
story.extend(fig("analises/figuras/fig04_distribuicao_zeros_inflacao.png", "Figura 4 — Distribuição e inflação de zeros."))
story.append(P("31,30% de zeros no nível loja-família-dia; após agregação por família-dia cai para 14,72%, reduzindo intermitência extrema.", 'PT'))
story.extend(fig("analises/figuras/fig05_promocoes_e_vendas.png", "Figura 5 — Promoções e vendas."))
story.extend(fig("analises/figuras/fig06_feriados_e_terramoto.png", "Figura 6 — Feriados e efeito do terramoto de 2016."))
story.extend(fig("analises/figuras/fig07_oil_transacoes_correlacoes.png", "Figura 7 — Petróleo, transacções e correlações."))
story.extend(fig("analises/figuras/fig08_outliers_familias.png", "Figura 8 — Outliers por família."))
story.append(P("Promoções e alguns feriados associam-se a variações de procura; o terramoto (16/04/2016) gera choque visível. Outliers são picos reais (não removidos).", 'PT'))

# 6
story.append(P("6. Modelação e experimentação", 'H1'))
story.append(P("<b>Formulação:</b> regressão supervisionada em série temporal; alvo = sales por família-dia; horizonte H=7 dias. Features usam apenas informação até t−7 (origem), evitando leakage.", 'PT'))
story.append(P("<b>Features:</b> calendário (dia/semana/mês/ano, seno/cosseno, fim-de-semana), lags (7/14/21/28), médias/desvios móveis (7/14/28), variações, promoções (valor e lags), petróleo (ffill até t−7 + idade), transacções (lag seguro), feriados/eventos e one-hot da família (33). Warm-up: remoção de 1.122 linhas sem 28 dias de histórico (54.582 linhas modeláveis).", 'PT'))
story.append(P("<b>Validação:</b> walk-forward 5 folds + embargo 7 dias; selecção com alvo ≤ 2016-12-31. Holdout temporal final: treino até 2016-12-31 (47.091), calibração 2017-01-07 a 2017-04-30 (3.762), teste 2017-05-08 a 2017-08-15 (3.300, 100 dias).", 'PT'))
story.extend(fig("analises/figuras/fig09_esquema_validacao_temporal.png", "Figura 9 — Esquema de validação temporal e holdout.", max_height=7*cm))
story.extend(fig("analises/figuras/fig10_cv_validacao_walkforward.png", "Figura 10 — Folds walk-forward.", max_height=7*cm))
models_rows = [
    ["Baseline_Sazonal_7","Baseline","Valor do mesmo dia da semana anterior (lag 7)."],
    ["Baseline_MediaMovel_28","Baseline","Média das últimas 4 semanas."],
    ["Ridge","Supervisionado","Regressão linear com regularização L2 (alpha testado)."],
    ["RandomForest","Supervisionado","Ensemble de árvores; capta não linearidades/interacções."],
    ["HistGradientBoosting","Supervisionado","Boosting por histogramas; eficiente em dados tabulares."]
]
story.append(make_table(["Modelo","Tipo","Descrição/justificação"], models_rows, col_widths=[3.8*cm,2.8*cm,9.6*cm]))
story.append(P("Tabela 4 — Modelos comparados.", 'Caption'))
cv_rows = [
    ["RandomForest","RandomForest_C1","depth=18, max_features=0.6, min_leaf=10, n=200","10.549","2.590","11.288","10,79%","145,1"],
    ["HistGradientBoosting","HGB_C1","lr=0.05, max_iter=250, max_leaf=31, min_leaf=80, l2=1","10.679","2.789","11.400","11,62%","35,2"],
    ["Ridge","Ridge_C3","alpha=100.0","13.055","3.760","13.522","15,67%","2,3"]
]
story.append(make_table(["Modelo","Config.","Hiperparâmetros","RMSE CV","MAE OOF","RMSE OOF","WAPE OOF","Tempo(s)"], cv_rows, col_widths=[2.5*cm,2.0*cm,4.7*cm,1.3*cm,1.2*cm,1.2*cm,1.2*cm,1.1*cm], small=True))
story.append(P("Tabela 5 — Melhores configurações por modelo (validação walk-forward; critério: menor RMSE médio). Seleccionado: RandomForest_C1.", 'Caption'))

# 7
story.append(P("7. Avaliação e validação", 'H1'))
story.append(P("<b>Métricas usadas:</b> MAE, RMSE, R², WAPE (erro percentual ponderado pelo volume — adequado com zeros), sMAPE e Bias. MAPE simples reportado apenas como complementar (instável com valores reais próximos de zero).", 'PT'))
test_rows = [
    ["Baseline_MediaMovel_28","4.511,71","12.881,42","0,950","17,49%","25,92%","+1,32%"],
    ["Baseline_Sazonal_7","3.289,81","10.740,44","0,965","12,75%","18,98%","+1,77%"],
    ["Ridge","2.868,71","9.081,51","0,975","11,12%","18,81%","-1,09%"],
    ["HistGradientBoosting","1.964,50","6.121,27","0,989","7,61%","17,51%","-0,52%"],
    ["RandomForest (seleccionado)","1.843,12","5.759,01","0,990","7,14%","15,67%","+0,93%"],
]
story.append(make_table(["Modelo","MAE","RMSE","R²","WAPE","sMAPE","Bias"], test_rows, col_widths=[4.2*cm,1.8*cm,1.9*cm,1.1*cm,1.3*cm,1.3*cm,1.3*cm], small=True))
story.append(P("Tabela 6 — Resultados no teste temporal (2017-05-08 a 2017-08-15; n=3.300).", 'Caption'))
story.append(P(
    "O Random Forest foi o melhor em MAE/RMSE/WAPE/sMAPE. Redução vs baseline sazonal: MAE −44,0%, RMSE −46,4%, WAPE −44,0%. "
    "Bootstrap por blocos de data (2.000 repetições) da diferença RMSE(modelo−baseline): −4.981; IC95% [−6.696 ; −3.467]; P(modelo melhor)=100%.", 'PT'))
story.extend(fig("analises/figuras/fig11_comparacao_metricas_teste.png", "Figura 11 — Comparação de métricas no teste."))
story.extend(fig("analises/figuras/fig12_reais_vs_previstos.png", "Figura 12 — Valores reais vs previstos."))
story.append(P("<b>Incerteza (intervalos conformais 90%, split, por família):</b> cobertura global 94,18%; largura média 11.665; largura mediana 960. Intervalo global teve cobertura 91,30% mas subcobertura no quartil de maior volume (65,5%), pelo que se preferiu o intervalo por família.", 'PT'))
story.extend(fig("analises/figuras/fig13_intervalos_conformais.png", "Figura 13 — Intervalos conformais de 90%."))

# 8
story.append(P("8. Interpretação e discussão", 'H1'))
story.extend(fig("analises/figuras/fig14_residuos_e_ganhos_por_familia.png", "Figura 14 — Resíduos e ganhos por família."))
story.append(P(
    "O modelo melhora a baseline em 30/33 famílias. Maiores ganhos (RMSE): GROCERY I (−53,7%), DELI (−53,6%), MEATS (−53,2%), PERSONAL CARE (−48,7%). "
    "Piores casos: SCHOOL AND OFFICE SUPPLIES (+12,9% vs baseline), BOOKS (+5,1%), FROZEN FOODS (~0%) — famílias irregulares/baixo volume onde a regra simples é competitiva.", 'PT'))
story.append(P(
    "Por regime: com promoção WAPE 7,13% (baseline 12,73%); sem promoção WAPE 8,19% (baseline 14,46%) — melhoria em ambos. "
    "Stress test terramoto (2016-04-16 a 2016-05-15): WAPE modelo 21,45% vs baseline 28,23%, mas pior que fora da janela (8,95%), mostrando sensibilidade a choques raros.", 'PT'))
story.extend(fig("analises/figuras/fig15_importancia_permutacao.png", "Figura 15 — Importância por permutação.", max_height=8*cm))
imp_rows = [
    ["family","70.709","Nível/base de procura da família."],
    ["lag_7","32.362","Sazonalidade semanal (mesmo dia da semana anterior)."],
    ["rmean_28","2.193","Nível médio das últimas 4 semanas."],
    ["lag_14","1.768","Padrão quinzenal."],
    ["day","1.704","Efeito intra-mensal."],
    ["rmean_7","1.154","Nível recente curto prazo."],
]
story.append(make_table(["Atributo","ΔRMSE médio (permutação)","Interpretação"], imp_rows, col_widths=[3.2*cm,3.2*cm,9.8*cm]))
story.append(P("Tabela 7 — Principais atributos por importância de permutação.", 'Caption'))
story.append(P("A dominância de família e lags/médias móveis é coerente com retalho: procura depende da categoria e do comportamento recente/semanal.", 'PT'))

story.append(P("<b>8.1 Granularidade loja × família (reconciliação hierárquica)</b>", 'H2'))
story.append(P(
    "O enunciado solicita previsões por loja e família. O modelo supervisionado seleccionado opera ao nível família × dia (soma das 54 lojas), "
    "mantendo-se inalterado para preservar os resultados validados. O script <i>scripts/06_desagregacao_loja_familia.py</i> reparte cada previsão "
    "familiar pela participação histórica de cada loja na família na janela de 29 dias terminando na origem (t−35 a t−7), sem fuga de informação para o alvo em t, "
    "com fallback uniforme 1/54 quando não há histórico. A soma por família reconcilia exactamente com a previsão validada (erro máximo 1,16e−10). "
    "Avaliação no mesmo holdout temporal, ao nível loja × família × dia (178.200 observações):", 'PT'))
sf_rows = [
    ["Desagregação hierárquica (partição 29d até t−7)", "78,21", "275,53", "16,37%", "0,956"],
    ["Partição uniforme 1/54", "245,54", "783,46", "51,39%", "0,648"],
    ["Baseline loja-família lag7", "112,88", "475,79", "23,63%", "0,870"],
]
story.append(make_table(["Abordagem", "MAE", "RMSE", "WAPE", "R²"], sf_rows,
                        col_widths=[6.2*cm, 2.4*cm, 2.4*cm, 2.4*cm, 2.4*cm], small=True))
story.append(P("Tabela 8 — Avaliação ao nível loja × família × dia (analises/tabelas/avaliacao_loja_familia.csv).", 'Caption'))
story.append(P(
    "As previsões futuras para 16–22/08/2017 estão em <i>modelos/previsoes_futuras_loja_familia.csv</i> (12.474 linhas). "
    "Limitação: a participação por loja é estimada do histórico recente e não modela isoladamente promoções ou encerramentos locais; "
    "os intervalos por loja são alocados proporcionalmente aos intervalos conformais por família e não são calibrados ao nível loja-família.", 'PTSmall'))

story.append(P("<b>Limitações e ética</b>", 'H2'))
story += bullet([
    "Dados de 2013–2017 (Equador) — generalização limitada a outros contextos/períodos.",
    "Modelo treinado por família-dia; a granularidade loja-família é obtida por desagregação hierárquica, não por treino directo por loja.",
    "Choques externos (terramoto, eventos raros) degradam desempenho.",
    "Famílias intermitentes/baixo volume têm erro relativo alto; MAPE inadequada com zeros (usou-se WAPE/sMAPE).",
    "Não inclui clima, stock, preço interno ou concorrência.",
    "Dados públicos/anonimizados; sem dados pessoais. Protótipo académico — não usar para decisão operacional real sem validação.",
    "Uso de IA generativa (ChatGPT) declarado na Secção 10; resultados verificados pelos autores com execução dos scripts e artefactos gerados."
])

# 9
story.append(P("9. Conclusão", 'H1'))
story.append(P(
    "O projecto implementou um pipeline completo de Mineração de Dados para previsão de vendas: auditoria, preparação, EDA, modelação, avaliação e comunicação. "
    "O Random Forest seleccionado apresentou o melhor desempenho no teste temporal (WAPE 7,14%; RMSE 5.759), superando a baseline sazonal com ganho estatisticamente robusto. "
    "A solução é reprodutível e adequada como apoio de planeamento de curto prazo, incluindo previsões desagregadas para loja × família × dia por reconciliação hierárquica, "
    "desde que acompanhada de monitorização humana em períodos de choque e categorias intermitentes. "
    "Trabalhos futuros: treino directo por loja-família com modelos hierárquicos, inclusão de variáveis externas e tratamento específico de intermitência.", 'PT'))

# 10
story.append(P("10. Comunicação e reprodutibilidade", 'H1'))
story.append(P("<b>Ambiente:</b> Python 3.14.4 (Windows 11), numpy 2.3.5, pandas 2.3.3, scikit-learn 1.8.0, scipy 1.17.0, matplotlib 3.10.8, joblib 1.5.3, streamlit 1.69.0, reportlab 5.2.0. Semente: 42. Dependências com limites de versão em <i>requirements.txt</i> (scikit-learn&lt;1.9) para preservar a compatibilidade do modelo guardado.", 'PT'))
story.append(P("<b>Ordem de execução:</b>", 'H2'))
story += bullet([
    "<font name='Courier'>pip install -r requirements.txt</font>",
    "<font name='Courier'>python scripts/01_auditoria.py</font>",
    "<font name='Courier'>python scripts/02_limpeza_dados.py</font>",
    "<font name='Courier'>python scripts/03_analise_exploratoria.py</font>",
    "<font name='Courier'>python scripts/04_modelagem.py</font>",
    "<font name='Courier'>python scripts/06_desagregacao_loja_familia.py</font>",
    "<font name='Courier'>python scripts/05_gerar_relatorio.py</font>",
    "<font name='Courier'>python -m streamlit run dashboard/app.py</font>",
])
story.append(P("<b>Estrutura (principal):</b>", 'H2'))
story.append(Preformatted(
"""PREVISAO_VENDAS/
  dados_originais/          # CSVs Kaggle
  dados_tratados/           # painel limpo e dataset de modelação
  scripts/                  # 01_auditoria.py ... 05_gerar_relatorio.py
  src/                      # config, dados, features, modelos, utils
  analises/figuras/         # fig01..fig16
  analises/tabelas/         # auditoria, EDA, métricas, intervalos
  analises/*.json           # resumos (auditoria/EDA/modelagem)
   modelos/                  # modelo_seleccionado.joblib, previsões e desagregação loja-família
  dashboard/app.py          # Streamlit
  entrega/Relatorio_Tecnico_Previsao_Vendas.pdf
  requirements.txt
  README.md""", styles['Code']))
story.append(P("<b>Registo de contribuição:</b>", 'H2'))
story.append(P("Trabalho realizado em conjunto por <b>Felícia Kianda (20221234)</b> e <b>Wissel Filipe (20221490)</b>, "
               "no âmbito da 2.ª Prova Parcelar de Mineração de Dados (ISPTEC, 2026/2027), sem repartição formal de tarefas registada.", 'PTSmall'))
story.append(P("<b>Uso de IA generativa:</b> Durante o desenvolvimento e a documentação deste projecto foi utilizado o <b>ChatGPT</b> como apoio à compreensão de conceitos, revisão e organização de conteúdos, esclarecimento de dúvidas e apoio à documentação. Todas as respostas, sugestões e informações foram analisadas e verificadas pelos estudantes através do código, dos dados, dos testes e dos resultados efectivamente obtidos. A IA não substitui a autoria, a implementação, a compreensão nem a responsabilidade dos estudantes pelo trabalho entregue.", 'PTSmall'))
story.append(P("<b>Evidência de verificação:</b> as 13 páginas deste relatório e as 9 capturas do dashboard (6 secções e filtros de método/família) foram guardadas em <i>entrega/verificacao_visual/</i> para conferência visual pelos integrantes antes da entrega.", 'PTSmall'))

# 11 refs
story.append(P("11. Referências", 'H1'))
refs = [
    "Corporación Favorita. <i>Store Sales – Time Series Forecasting</i>. Kaggle. https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data (acesso em 28/12/2026).",
    "Hyndman, R. J., & Athanasopoulos, G. (2021). <i>Forecasting: Principles and Practice</i> (3rd ed.). OTexts. https://otexts.com/fpp3/",
    "Breiman, L. (2001). Random Forests. <i>Machine Learning</i>, 45(1), 5–32.",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. <i>JMLR</i>, 12, 2825–2830.",
    "Romano, Y., Patterson, E., & Candès, E. (2019). Conformalized Quantile Regression. <i>NeurIPS</i>.",
    "McKinney, W. (2010). Data Structures for Statistical Computing in Python. <i>Proc. 9th Python in Science Conference</i>.",
    "scikit-learn documentation. https://scikit-learn.org/ (acesso em 28/12/2026).",
    "pandas documentation. https://pandas.pydata.org/ (acesso em 28/12/2026)."
]
for i, r in enumerate(refs, 1):
    story.append(P(f"[{i}] {r}", 'PTSmall'))

def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT_REGULAR, 8)
    canvas.setFillColor(colors.HexColor('#555555'))
    canvas.drawString(2*cm, 1.2*cm, "ISPTEC — Mineração de Dados — 2.ª PP (2026/2027) | Previsão de Vendas Corporación Favorita")
    canvas.drawRightString(A4[0]-2*cm, 1.2*cm, f"Página {doc.page}")
    canvas.restoreState()

doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=2*cm)
doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
print(out)

