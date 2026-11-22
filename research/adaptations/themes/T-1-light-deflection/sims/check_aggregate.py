#!/usr/bin/env python3
"""T-1, отклонение света вблизи массы: несущие числа агрегата и проверка по объявленным критериям.

Запуск: python3 check_aggregate.py  (только стандартная библиотека; пишет _check_aggregate.json рядом).
Критерии К-1, К-2, перечень фактов, правила исключения и исходы — секция «Критерии проверки» файла
../aggregate.md. Числа наблюдений — именованные константы со ссылкой на карточку факта
(../../../facts/OBS-N-*.md) и её строку.

Каждый факт относится к одному из двух типов наблюдаемой:
  "direction" — смещение видимого направления (OBS-1, OBS-3, OBS-10);
  "timing"    — времена прихода сигнала: разности времён прихода на антеннах РСДБ (OBS-2; направление из них
                получают обработкой по волновой модели), сдвиг частоты несущей (OBS-4 Cassini) и длительность
                прохождения (OBS-4 Viking).
Посылка о среде (особое правило темы 3 (iii)): числа фактов "timing" поправлены за корону по закону дисперсии
волны в плазме (n^2 = 1 - w_p^2/w^2, A-5 E-4), числа OBS-1 Принсипи 1919 и 2017 г. — за рефракцию в атмосфере
по формулам (A-5 S-3);
посылка выполнена только в формулировках с законом прохождения света через вещество (поле "medium_law"), в
остальных исход по этим фактам — НЕПОЛНА. У OBS-3, OBS-1 Собрал 1919 и OBS-10 поправки за среду в обработке нет.
Предсказание формулировки — отношение к опорному значению 4GM/(c^2 b) для направления и
2GM/c^3 * ln(4 r1 r2 / b^2) для времени. Закон связи наблюдаемой с формулировкой — часть формулировки
(особое правило темы 3 (i)); если для типа наблюдаемой или для отдельного факта его нет — предсказание None.
Два вида «нет числа» различаются (особые правила темы 3, 4):
  - формулировка не даёт предсказания (закона связи нет; ai/scientific-method.md п. 3.1) — исход по этим
    фактам «НЕПОЛНА» (INCOMPLETE);
  - посылки обработки факта не выполнены ни в одной формулировке (UNDETERMINED_FOR_ALL) — исход
    «НЕ ОПРЕДЕЛЁН» (UNDETERMINED), неполноты не создаёт.
Вердикт формулировки — по старшинству: REJECTED > QUESTIONABLE > INCOMPLETE > PASS.
"""
import json
import math
import os


def sig(x, n=9):
    """Округление до n значащих цифр (для записи в сводку)."""
    return float(f"{x:.{n}g}")


# --- постоянные ---------------------------------------------------------------------------------
C = 299_792_458.0            # м/с, точное значение (определение метра)
GM_SUN = 1.3271244e20        # м^3/с^2, номинальное значение, резолюция B3 МАС 2015 (A-1, source.md, L-9)
R_SUN = 6.957e8              # м, номинальный радиус Солнца, там же
AU = 1.495978707e11          # м, астрономическая единица (резолюция B2 МАС 2012)
RAD_TO_ARCSEC = 180.0 / math.pi * 3600.0
PE_TO_SIGMA = 1.0 / 0.6745   # вероятная ошибка -> стандартное отклонение

# --- критерии (объявление — ../aggregate.md, «Критерии проверки») ---------------------------------
K1_SIGMA = 3.0               # К-1: сходится при |z| <= 3
K2_SIGMA = 5.0               # К-2: отвергнута при |z| > 5 хотя бы по одному определённому факту

# --- из формулировки (Ag-6) -----------------------------------------------------------------------
theta_full = 4.0 * GM_SUN / (C**2 * R_SUN) * RAD_TO_ARCSEC   # у края Солнца, угл. сек.
theta_half = theta_full / 2.0                                # половина угла
U_SUN_SURFACE = GM_SUN / (C**2 * R_SUN)                      # U у края Солнца
U_1AU = GM_SUN / (C**2 * AU)                                 # U на орбите Земли

# --- факты темы ----------------------------------------------------------------------------------
# Отношение к опорному и его стандартная погрешность; публикации с параметром gamma пересчитываются
# как (1 + gamma)/2 и sigma_gamma/2 (посылка карточки: подгонка множителя в опорной формуле).
def from_gamma(g, sg):
    return (1.0 + g) / 2.0, sg / 2.0


def from_arcsec(val, sd):
    return val / theta_full, sd / theta_full


FACTS = {
    # OBS-1, затмения: смещение у края диска, угл. сек.
    "OBS-1 Собрал 1919": ("direction", *from_arcsec(1.98, 0.12 * PE_TO_SIGMA),
                          "OBS-1 R-1: 1,98″, вероятная ошибка 0,12″"),
    "OBS-1 Принсипи 1919": ("direction", *from_arcsec(1.61, 0.30 * PE_TO_SIGMA),
                            "OBS-1 R-1: 1,61″, вероятная ошибка 0,30″"),
    # погрешность 3 % — тип в карточке не указан, принята за стандартное отклонение
    "OBS-1 затмение 2017": ("direction", *from_arcsec(1.752, 0.03 * 1.752),
                            "OBS-1 R-5: 1,752″, погрешность 3 % (принята за стандартную)"),
    # OBS-2, РСДБ: разности задержек, полученные корреляцией записанных на антеннах колебаний
    "OBS-2 R-1": ("timing", *from_gamma(0.99983, 0.00045), "OBS-2 R-1: gamma = 0,99983 ± 0,00045"),
    "OBS-2 R-2": ("timing", *from_gamma(0.9998, 0.0003), "OBS-2 R-2: gamma = 0,9998 ± 0,0003 (68 %)"),
    "OBS-2 R-4": ("timing", *from_gamma(0.99992, 0.00012), "OBS-2 R-4: gamma = 0,99992 ± 0,00012"),
    # OBS-3, Hipparcos: направления по всему небу
    "OBS-3 R-1": ("direction", *from_gamma(0.997, 0.003), "OBS-3 R-1: gamma = 0,997 ± 0,003"),
    # OBS-4: Cassini — сдвиг частоты несущей; Viking — прямое измерение длительности прохождения
    "OBS-4 R-1 Cassini": ("timing", *from_gamma(1.0 + 2.1e-5, 2.3e-5),
                          "OBS-4 R-1: gamma - 1 = (2,1 ± 2,3)e-5"),
    # 0,002 — удвоенная формальная сигма с учётом систематики (R-3, аннотация); принята за стандартную
    "OBS-4 R-3 Viking": ("timing", *from_gamma(1.000, 0.002),
                         "OBS-4 R-3: gamma = 1,000 ± 0,002 (удвоенная формальная сигма, с систематикой; "
                         "принята за стандартную)"),
    # OBS-10, одна галактика: посылка о расстояниях в формулировках не выполнена -> НЕ ОПРЕДЕЛЁН для всех
    "OBS-10": ("direction", *from_gamma(0.97, 0.09), "OBS-10 R-1: gamma = 0,97 ± 0,09 (68 %)"),
}
UNDETERMINED_FOR_ALL = {"OBS-10": "не выполнена посылка о расстояниях: расстояния — из красных смещений при "
                                  "космологии Planck (OBS-10 R-1); "
                                  "ньютонова динамика звёзд — выполнена (стр. 40, как для OBS-2); разбиение массы "
                                  "на звёзды, гало и чёрную дыру — свободное, γ от него не зависит (R-1)"}
# Чувствительность, не входит в максимумы (те же данные, что OBS-3 R-1): погрешность, увеличенная в 2,6 раза
SENSITIVITY = {"OBS-3 R-1, погрешность × 2,6 (OBS-3 R-2)": ("direction", *from_gamma(0.997, 0.003 * 2.6))}
# Вне максимумов (особое правило темы 4):
#   OBS-11 — закон Ag-6 принят в обработке целиком, без свободного множителя, выход — распределение
#            источника; формулировку не проверяет;
#   OBS-1, астрограф Собрала 0,93″ — опубликован в R-1 (стр. 331) как «discordant by an amount much beyond the
#            limits of its accidental error» и отброшен авторами в той же публикации по систематике масштаба
#            (расфокусировка, стр. 309, 312); его z — строка чувствительности ниже. Исключение объявлено после
#            чисел (особое правило темы 4 (ii)); при включении исход зависит от модели масштаба, которую R-1 не
#            выбирает: масштаб по пластинкам — REJECTED, масштаб по рефракции и аберрации — PASS.
EXCLUDED = {
    "OBS-1 Собрал, астрограф 0,93″": "отброшен авторами в первичной публикации (R-1, стр. 331) по систематике "
                                    "масштаба (стр. 309, 312); при включении исход зависит от модели масштаба: "
                                    "по пластинкам — REJECTED, по рефракции и аберрации — PASS; z всех обработок — "
                                    "astrograph_sensitivity",
    "OBS-11": "закон Ag-6 принят в обработке целиком, без свободного множителя; выход — распределение источника",
}

# --- формулировки: предсказание (отношение к опорному) по типу наблюдаемой ---------------------------
# Необязательные поля: "pred_sigma" — погрешность расчётного значения (К-1, в квадратуре);
# "used_for_fit" — факты, по которым подобран параметр строки (в её проверки не входят);
# "no_law" — почему нет предсказания для типа (исход НЕПОЛНА); "medium_law" — в формулировке есть закон
# прохождения света через вещество (I-14; посылка обработки фактов "timing" и OBS-1).
_, _r3, _s3, _ = FACTS["OBS-3 R-1"]
K_FIT, K_FIT_SIGMA = 2.0 * _r3, 2.0 * _s3          # k по OBS-3: угол k/2 = 0,9985 ± 0,0015 от опорного

# Частица (прочтение (б) + I-1 + k_v): угол k_v/2. Закона прохождения частицы через плазму короны в формулировке
# нет, а все факты времён прихода поправлены за корону по волновой модели (A-5 E-4) -> НЕПОЛНА по ним при любом
# прочтении связи «сигнал — частицы» (особое правило темы 3 (iii)). Числа при связи «время прихода узора = время пролёта» и явной посылке о
# плазме — particle_conditional, в вердикт не входят.
NO_LAW_TIMING_A = "в прочтении (а) нет закона распространения (скорости) света"
MEDIUM_CORRECTED_DIRECTIONS = {
    k: "посылка обработки не выполнена: число поправлено за рефракцию в атмосфере по формулам (R-1 § 33; "
       "R-5 § 2.6); закона прохождения света через вещество в формулировке нет (особое правило 3 (iii))"
    for k in ("OBS-1 Принсипи 1919", "OBS-1 затмение 2017")}
# OBS-1 Собрал 1919 — вне класса: масштаб подогнан вместе с отклонением (R-1 § 19–21), поправки § 22 в число
# 1,98″ не вносились (решение (и) README раздела)
NO_PLASMA_LAW = ("посылка обработки не выполнена: факт поправлен за корону по закону дисперсии волны в плазме "
                 "(A-5 E-4), в формулировке закона прохождения через плазму нет")

FORMULATIONS = {
    # волновые формулировки: закон дисперсии в плазме — у донора I-2 (A-5 E-4), посылка обработки выполнена
    "aggregate Ag-6": {"direction": 1.0, "timing": 1.0, "medium_law": True},
    # закон часов с суммарным коэффициентом 2, без закона мер (a = 2, b = 0): для фактов T-1 то же, что Ag-6
    "clocks 1+2U, measures unchanged": {"direction": 1.0, "timing": 1.0, "medium_law": True},
    # прочтение (а): сила на свет равна нулю; времена прихода — НЕПОЛНА
    "reading (a): no action on light": {"direction": 0.0, "timing": None, "no_law": NO_LAW_TIMING_A},
    # волновой вариант n = 1 + U (закон часов I-3 без закона мер I-4)
    "wave n = 1 + U": {"direction": 0.5, "timing": 0.5, "medium_law": True},
    # частица с k_v = 1 (I-9; совпадает с A-3)
    "corpuscle k_v = 1": {"direction": 0.5, "timing": -0.5},
    # контрольная строка (особое правило темы 5): k_v = k, k подобран по OBS-3 — один подгоняемый параметр;
    # это не I-9 (I-9 — k_v = 1); OBS-3 в её проверки не входит
    "control: corpuscle k_v = k (k from OBS-3)": {"direction": K_FIT / 2.0, "timing": -K_FIT / 2.0,
                                                  "pred_sigma": K_FIT_SIGMA / 2.0, "used_for_fit": {"OBS-3 R-1"}},
}


def outcome(max_abs_z):
    if max_abs_z is None:
        return "UNDETERMINED"
    if max_abs_z <= K1_SIGMA:
        return "PASS"
    if max_abs_z <= K2_SIGMA:
        return "QUESTIONABLE"
    return "REJECTED"


def verdict(max_abs_z, incomplete_types):
    """Старшинство: REJECTED > QUESTIONABLE > INCOMPLETE > PASS (особое правило темы 3)."""
    base = outcome(max_abs_z)
    if base in ("REJECTED", "QUESTIONABLE"):
        return base
    return "INCOMPLETE" if incomplete_types else base


def z_of(ratio, sigma, pred, f):
    return (ratio - pred) / math.hypot(sigma, f.get("pred_sigma", 0.0))


facts_out = {k: {"type": t, "ratio": sig(r), "sigma": sig(s), "source": src}
             for k, (t, r, s, src) in FACTS.items()}
checks = {}
for name, f in FORMULATIONS.items():
    rows, determined, incomplete = {}, [], set()
    for key, (typ, ratio, sigma, _src) in FACTS.items():
        p = f[typ]
        if key in f.get("used_for_fit", ()):
            rows[key] = {"prediction": sig(p), "z": None, "result": "USED_FOR_FIT",
                         "reason": "по этому факту подобран параметр строки; проверкой не служит"}
            continue
        if key in UNDETERMINED_FOR_ALL:
            z = None if p is None else z_of(ratio, sigma, p, f)
            rows[key] = {"prediction": None if p is None else sig(p), "z": None if z is None else sig(z, 6),
                         "result": "UNDETERMINED", "reason": UNDETERMINED_FOR_ALL[key]}
            continue
        if p is None:
            incomplete.add(typ)
            rows[key] = {"prediction": None, "z": None, "result": "INCOMPLETE", "reason": f["no_law"]}
            continue
        if not f.get("medium_law") and (typ == "timing" or key in MEDIUM_CORRECTED_DIRECTIONS):
            incomplete.add(typ)
            reason = NO_PLASMA_LAW if typ == "timing" else MEDIUM_CORRECTED_DIRECTIONS[key]
            rows[key] = {"prediction": sig(p), "z": None, "result": "INCOMPLETE", "reason": reason}
            continue
        z = z_of(ratio, sigma, p, f)
        determined.append(abs(z))
        rows[key] = {"prediction": sig(p), "z": sig(z, 6), "result": outcome(abs(z))}
    m = max(determined) if determined else None
    # flip (ai/scientific-method.md п. 3.3): сколько строк перечня по отдельности дают |z| > K-2
    over_k2 = sorted(k for k, r in rows.items() if r.get("z") is not None and r["result"] == "REJECTED")
    checks[name] = {"facts": rows, "max_abs_z_determined": None if m is None else sig(m, 6),
                    "facts_over_K2": over_k2,
                    "incomplete_types": sorted(incomplete), "verdict": verdict(m, incomplete)}

sensitivity = {}
for key, (typ, ratio, sigma) in SENSITIVITY.items():
    sensitivity[key] = {n: sig(z_of(ratio, sigma, f[typ], f), 6) for n, f in FORMULATIONS.items()
                        if f[typ] is not None and "OBS-3 R-1" not in f.get("used_for_fit", ())}

# --- строка чувствительности: астрограф Собрала (особое правило темы 4 (ii); в максимумы не входит) ----
# Все обработки одних и тех же пластинок (данные — OBS-1; R-1 сверена составителями по тексту, стр. 309–312,
# 331, 2026-11-22):
#   R-1, стр. 310, таблица IX: α у края по каждой пластинке (18 строк, пластинка 7 — с двумя пластинками
#        сравнения), среднее 0,86″ — ошибка по разбросу вычисляется ниже;
#   R-1, стр. 311–312: 16 значений a + 0,240e (оборотов винта) по звёздам 3, 4, 5, 6, 10; при e = +0r,082
#        (среднее таблицы IX) — 0,93″; при e = +0r,020 (рефракция и аберрация) — 1,52″. Ошибка считается по
#        пластинкам: α_i = c_i − 0,240·e_i с масштабом e_i каждой пластинки из таблицы IX — так неопределённость
#        масштаба входит в разброс (модель «масштаб по пластинкам»); при масштабе из рефракции и аберрации e
#        одинаков у всех пластинок, и разброс — только по c_i;
#   R-1, стр. 312: решение по каждой пластинке методом наименьших квадратов — среднее 0,99″, разброс не приведён;
#   R-1, стр. 331: «0”·93 discordant by an amount much beyond the limits of its accidental error»;
#   R-3 (письмо Эддингтона Дайсону 21.10.1919, через R-3): «the probable errors of both are I think below 0”.1» —
#        предварительная оценка (опубликованная в. о. 4-дюймового — 0,12″), второе основание;
#   R-2 (Harvey 1979, через R-3, «вторично»): астрограф 1,55 ± 0,34″, 4-дюймовый 1,90 ± 0,11″, вместе 1,87 ± 0,13″;
#   R-7 (Everitt 1980, через R-3, «вторично»; критика, оспорена в R-3): 0,93 ± 0,05″.
# Какая модель масштаба верна, R-1 не решает (стр. 309); исход при включении астрографа даётся по обеим.
TABLE_IX_ALPHA_ARCSEC = (1.28, 0.97, 1.09, 1.28, 0.97, 0.82, 0.00, 0.00, 0.82, 0.31, 1.01, 1.24, 1.91, 0.74,
                         0.70, 0.70, 0.47, 1.17)                      # R-1, стр. 310, последний столбец
TABLE_IX_ALPHA_REV = (0.033, 0.025, 0.028, 0.033, 0.025, 0.021, 0.000, 0.000, 0.021, 0.008, 0.026, 0.032, 0.049,
                      0.019, 0.018, 0.018, 0.012, 0.030)              # R-1, стр. 310, столбец α (обороты)
P311_A_PLUS_024E_REV = (0.056, 0.049, 0.047, 0.059, 0.050, 0.059, 0.036, 0.046, 0.035, 0.048, 0.045, 0.059,
                        0.026, 0.024, 0.028, 0.029)                   # R-1, стр. 311, пластинки 1–12, 15–18
ASTROGRAPH_ARCSEC = 0.93             # R-1, стр. 312, 331
ASTROGRAPH_LSQ_ARCSEC = 0.99         # R-1, стр. 312
ASTROGRAPH_ALT_SCALE_ARCSEC = 1.52   # R-1, стр. 312
EDDINGTON_PE_BOUND = 0.10            # R-3, письмо 1919 г.: в. о. «below 0”.1»
HARVEY_1979 = {"astrograph": (1.55, 0.34), "4-inch": (1.90, 0.11), "combined": (1.87, 0.13)}  # R-2 через R-3
EVERITT_1980 = (0.93, 0.05)          # R-7 через R-3


def mean_sd_se(xs):
    n = len(xs)
    mu = sum(xs) / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / (n - 1))
    return mu, sd, sd / math.sqrt(n)


def z_dir(val_arcsec, sd_arcsec, pred):
    return (val_arcsec / theta_full - pred) / (sd_arcsec / theta_full)


# масштаб e по каждой из 16 пластинок стр. 311 — из таблицы IX (пластинка 7: среднее двух пластинок сравнения)
TABLE_IX_E_REV_P311_PLATES = (0.089, 0.059, 0.101, 0.091, 0.076, 0.082, (0.119 + 0.166) / 2, 0.064, 0.129, 0.045,
                              0.061, 0.102, 0.036, 0.037, 0.109, 0.000)   # пластинки 1–12, 15–18
E_REFRACTION_ABERRATION_REV = 0.020    # R-1, стр. 312
E_COEFF = 0.240                        # R-1, стр. 311 (у пластинки 15 — 0,283; разница не учитывается)
TABLE_IX_PLATE7_ROWS = (6, 7)          # индексы двух строк пластинки 7 в TABLE_IX_ALPHA_ARCSEC

# перевод оборотов винта в угловые секунды у края — по самой таблице IX
REV_TO_ARCSEC = sum(TABLE_IX_ALPHA_ARCSEC) / sum(TABLE_IX_ALPHA_REV)
_t9 = [a for i, a in enumerate(TABLE_IX_ALPHA_ARCSEC) if i not in TABLE_IX_PLATE7_ROWS]
_t9.append(sum(TABLE_IX_ALPHA_ARCSEC[i] for i in TABLE_IX_PLATE7_ROWS) / 2)
mu9p, sd9p, se9p = mean_sd_se(_t9)                     # таблица IX, пластинка 7 — один раз (17 пластинок)
# по пластинкам: α_i = (c_i − 0,240·e_i) — масштаб каждой пластинки свой, неопределённость масштаба входит в разброс
alpha_plate = [(c - E_COEFF * e) * REV_TO_ARCSEC for c, e in zip(P311_A_PLUS_024E_REV, TABLE_IX_E_REV_P311_PLATES)]
mu_pp, sd_pp, se_pp = mean_sd_se(alpha_plate)
# модель масштаба «рефракция и аберрация»: e одинаков у всех пластинок, разброс — только по c_i
mu16, sd16, se16 = mean_sd_se(P311_A_PLUS_024E_REV)
alt_scale_arcsec = (mu16 - E_COEFF * E_REFRACTION_ABERRATION_REV) * REV_TO_ARCSEC
se_alt_arcsec = se16 * REV_TO_ARCSEC

DIRECTION_PREDICTIONS = {"aggregate Ag-6 (= A-1, A-2)": 1.0, "half angle (wave n = 1 + U; corpuscle — INCOMPLETE, rule 3 (iii))": 0.5}


def z_pair(val, err):
    return {n: sig(z_dir(val, err, p), 4) for n, p in DIRECTION_PREDICTIONS.items()}


astrograph = {
    "scale_models": {
        "plate_scale_per_plate (R-1 p.311-312 with e_i from table IX)": {
            "value_arcsec": sig(mu_pp, 4), "standard_error_arcsec": sig(se_pp, 4),
            "z": z_pair(mu_pp, se_pp), "published_value_arcsec": ASTROGRAPH_ARCSEC},
        "refraction_aberration_scale (R-1 p.312; = 1.52 in R-1)": {
            "value_arcsec": sig(alt_scale_arcsec, 4), "standard_error_arcsec": sig(se_alt_arcsec, 4),
            "z": z_pair(alt_scale_arcsec, se_alt_arcsec), "published_value_arcsec": ASTROGRAPH_ALT_SCALE_ARCSEC},
        "table_IX_per_plate_solution (R-1 p.310, plate 7 once; = 0.86 in R-1)": {
            "value_arcsec": sig(mu9p, 4), "standard_error_arcsec": sig(se9p, 4), "z": z_pair(mu9p, se9p)},
        "note": "R-1 модели масштаба не выбирает (стр. 309: «it is difficult to say whether this caused a real "
                "change of scale … or merely blurred the images»). 0,99″ (стр. 312, наименьшие квадраты по "
                "каждой пластинке) — разброс в R-1 не приведён («considerable range»), z не считается",
    },
    "R-1_p312_least_squares_0.99": {"value_arcsec": ASTROGRAPH_LSQ_ARCSEC, "z": None},
    "Eddington_letter_pe_below_0.10_for_0.93": z_pair(ASTROGRAPH_ARCSEC, EDDINGTON_PE_BOUND * PE_TO_SIGMA),
    "R-2_Harvey_1979": {
        k: {"value_arcsec": v, "standard_error_arcsec": s, "z": z_pair(v, s)}
        for k, (v, s) in HARVEY_1979.items()},
    "R-7_Everitt_1980_attributed_error": {
        "value_arcsec": EVERITT_1980[0], "error_arcsec": EVERITT_1980[1],
        "z_if_standard": z_pair(EVERITT_1980[0], EVERITT_1980[1]),
        "z_if_probable": z_pair(EVERITT_1980[0], EVERITT_1980[1] * PE_TO_SIGMA)},
    "note": "агрегат: PASS при особом правиле 4 (ii) (астрограф отброшен авторами, правило объявлено после чисел); "
            "при включении исход зависит от модели масштаба, которую R-1 не выбирает: масштаб по пластинкам — "
            "REJECTED, по рефракции и аберрации — PASS. Так же для A-1, A-2 и любой формулировки с полным углом. "
            "Ошибка — по разбросу пластинок. Строка 4-дюймового инструмента R-2 — переобработка пластинок, уже "
            "входящих в перечень, в максимумы не входит",
}

# --- частица: времена прихода при явной посылке о плазме (в вердикт не входит; особое правило темы 3 (iii)) ---
# Посылка (условная, в формулировке частицы её нет): связь «время прихода узора = время пролёта частиц» и
# «частица в плазме получает ту же добавку, что вычтена поправкой за корону». При ней:
particle_conditional = {
    "premises": ["связь: время прихода любого узора на сигнале = время пролёта частиц",
                 "частица в плазме короны получает ту же добавку, что вычтена поправкой по волновой модели "
                 "(в формулировке не задано)"],
    "z": {name: {k: sig((r - f["timing"]) / math.hypot(s, f.get("pred_sigma", 0.0)), 5)
                 for k, (typ, r, s, _src) in FACTS.items() if typ == "timing"}
          for name, f in FORMULATIONS.items() if name.startswith(("corpuscle", "control"))},
    "note": "без второй посылки знак расхождения не установлен: у фазовых наблюдаемых (несущая Cassini, фазовые "
            "задержки) вклад плазмы того же знака, что добавка частицы",
}

result = {
    "theme": "T-1",
    "constants": {"c_m_s": C, "GM_sun_m3_s2": GM_SUN, "R_sun_m": R_SUN, "AU_m": AU},
    "criteria": {"K1_sigma": K1_SIGMA, "K2_sigma": K2_SIGMA,
                 "fitted_parameters_in_this_calculation": "0; 1 — только в контрольных строках "
                                                          "«control: corpuscle k_v = k» (k по OBS-3; "
                                                          "OBS-3 в их проверки не входит)",
                 "verdict_order": "REJECTED > QUESTIONABLE > INCOMPLETE > PASS",
                 "note": "сумма коэффициентов Ag-4 + Ag-5 взята у моделей-доноров, сверенных с теми же фактами: "
                         "у A-1 коэффициенты следуют из уравнений поля и проверены этими опытами, у A-2 "
                         "лагранжиан подобран по совпадению с измерением; PASS агрегата по К-1 — сверка "
                         "задним числом, не независимая проверка"},
    "theta_full_arcsec": round(theta_full, 4),
    "theta_half_arcsec": round(theta_half, 4),
    "U_sun_surface": sig(U_SUN_SURFACE, 4),
    "U_1AU": sig(U_1AU, 4),
    "facts": facts_out,
    "excluded": EXCLUDED,
    "checks": checks,
    "sensitivity_not_in_maxima": sensitivity,
    "astrograph_sensitivity": astrograph,
    "particle_conditional": particle_conditional,
}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_check_aggregate.json")
with open(out, "w", encoding="utf-8") as fh:
    json.dump(result, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
print(json.dumps(result, ensure_ascii=False, indent=2))
