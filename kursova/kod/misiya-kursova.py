from ev3dev2.motor import MoveTank, OUTPUT_A, OUTPUT_B, SpeedPercent
from ev3dev2.sensor import INPUT_1, INPUT_2, INPUT_3, INPUT_6, INPUT_7
from ev3dev2.sensor.lego import ColorSensor, GyroSensor, UltrasonicSensor
import math
import time


KRUIZ = 72
MAKS_KOMANDA = 76
BICHNI_DATCHYKY = False
PIVNICH, SKHID, PIVDEN, ZAKHID = 0, 90, 180, 270
LIMIT_CHASU = 89.7
INTERVAL = 0.02
ROZGIN = 98
ROZGIN_ZADNIM = 65
PORIH_PROIMU = 75
PORIH_PIDHODU, PORIH_MITKY = 45, 67
VIDSTAN_DO_STINY = 31
MEZHA_KARTY = 300
ZMISCHENNYA_DALEKOMIRA_VID_OSI = 3.25
TSENTR_KORYDORU = 0
ZAKHIDNA_HILKA_X = -260
POCHATKOVA_OS_Y = -244
KROK_MIZH_HILKAMY = 130
KILKIST_HILOK = 5
CM_NA_HRADUS = math.pi * 10.0 / 360
VEKTORY_KURSU = {
    PIVNICH: (0, 1),
    SKHID: (1, 0),
    PIVDEN: (0, -1),
    ZAKHID: (-1, 0),
}

tank = MoveTank(OUTPUT_A, OUTPUT_B)
color = ColorSensor(INPUT_1)
front = UltrasonicSensor(INPUT_2)
gyro = GyroSensor(INPUT_3)
if BICHNI_DATCHYKY:
    ultra_pravo = UltrasonicSensor(INPUT_6)
    ultra_livo = UltrasonicSensor(INPUT_7)
pochatok = time.time()
perevireni = []
potochna_hilka = None
potocna_shvydkist = 0.0
chas_komandy = pochatok
os_x, os_y = ZAKHIDNA_HILKA_X, POCHATKOVA_OS_Y
ostannya_vidstan = 0
ostanniy_kut = PIVNICH


class Zavershennya(Exception):
    def __init__(self, prychyna):
        self.prychyna = prychyna


def log(podiya):
    print("%.1f с: %s" % (time.time() - pochatok, podiya))


def perevir_chas():
    if time.time() - pochatok >= LIMIT_CHASU:
        raise Zavershennya("ліміт часу")


def kilometry():
    return (tank.left_motor.position + tank.right_motor.position) * 0.5 * CM_NA_HRADUS


def chervone():
    r, g, b = color.rgb
    return 100 * r / (r + g + b) if r + g + b > 0 else 0


def pomylka_kursu(kurs, kut):
    return (kurs - kut + 180) % 360 - 180


def poza_osi():
    global os_x, os_y, ostannya_vidstan, ostanniy_kut
    vidstan = kilometry()
    kut = gyro.angle
    krok = vidstan - ostannya_vidstan
    seredniy_kut = ostanniy_kut + pomylka_kursu(kut, ostanniy_kut) * 0.5
    radiany = math.radians(seredniy_kut)
    os_x += krok * math.sin(radiany)
    os_y += krok * math.cos(radiany)
    ostannya_vidstan, ostanniy_kut = vidstan, kut
    return os_x, os_y, kut


def x_hilky(kolonka):
    return ZAKHIDNA_HILKA_X + (kolonka - 1) * KROK_MIZH_HILKAMY


def kola(live, prave):
    tank.on(SpeedPercent(max(-100, min(100, live))),
            SpeedPercent(max(-100, min(100, prave))))


def pryamo(shvydkist, kurs, kut=None):
    global potocna_shvydkist, chas_komandy
    zaraz = time.time()
    if kut is None:
        kut = gyro.angle
    popravka = max(-12, min(12, 1.65 * pomylka_kursu(kurs, kut)))
    limit = MAKS_KOMANDA - abs(popravka)
    shvydkist = max(-limit, min(limit, shvydkist))
    rozgin = ROZGIN_ZADNIM if shvydkist < 0 and abs(potocna_shvydkist) < 24 else ROZGIN
    krok = rozgin * min(0.06, zaraz - chas_komandy)
    if abs(shvydkist) > abs(potocna_shvydkist):
        pomylka = shvydkist - potocna_shvydkist
        potocna_shvydkist += max(-krok, min(krok, pomylka))
    else:
        potocna_shvydkist = shvydkist
    chas_komandy = zaraz
    kola(potocna_shvydkist + popravka, potocna_shvydkist - popravka)


def pryamoyu(shvydkist, kurs, poza, tsentr):
    x, y, kut = poza
    vx, vy = VEKTORY_KURSU[kurs]
    cx, cy = tsentr
    zbochennya = (x - cx) * vy - (y - cy) * vx
    napryamok = 1 if shvydkist >= 0 else -1
    zmina_kursu = max(-12, min(12, -0.8 * napryamok * zbochennya))
    if abs(zbochennya) > 10:
        shvydkist = napryamok * min(50, abs(shvydkist))
    pryamo(shvydkist, kurs + zmina_kursu, kut)


def halma(zalyshok, maksimum):
    return min(maksimum, max(10, 2.7 * zalyshok))


def zupynka():
    global potocna_shvydkist, chas_komandy
    tank.off()
    time.sleep(0.06)
    poza_osi()
    potocna_shvydkist = 0.0
    chas_komandy = time.time()


def povernuty(kurs):
    pochatok_povorotu = time.time()
    while True:
        perevir_chas()
        pomylka = pomylka_kursu(kurs, poza_osi()[2])
        if abs(pomylka) <= 1.5:
            zupynka()
            return
        rozgin = 7 + 105 * (time.time() - pochatok_povorotu)
        shvydkist = max(6, min(44, rozgin, abs(pomylka) * 0.85))
        if pomylka < 0:
            shvydkist = -shvydkist
        kola(shvydkist, -shvydkist)
        time.sleep(INTERVAL)


def perevir_mitku(kurs, misce):
    if chervone() < PORIH_PIDHODU:
        return

    zupynka()
    time.sleep(0.12)
    pryblyzhennya = kilometry()
    while chervone() < PORIH_MITKY:
        perevir_chas()
        if kilometry() - pryblyzhennya >= 15:
            zupynka()
            log("показ червоного не підтвердив мітку: " + misce)
            return
        if front.distance_centimeters < 12:
            raise Zavershennya("перешкода перед міткою")
        pryamo(8, kurs)
        time.sleep(INTERVAL)

    log("червону мітку підтверджено: " + misce)
    na_mittsi = kilometry()
    while kilometry() - na_mittsi < 4:
        perevir_chas()
        if front.distance_centimeters < 12:
            raise Zavershennya("перешкода під час заїзду на мітку")
        pryamo(12, kurs)
        time.sleep(INTERVAL)

    zupynka()
    time.sleep(0.35)
    zaznacheni_polozhennya = (tank.left_motor.position, tank.right_motor.position)
    pochatok_zupynky = time.time()
    while time.time() - pochatok_zupynky < 3:
        perevir_chas()
        if chervone() < PORIH_MITKY:
            raise Zavershennya("датчик зійшов з мітки під час зупинки")
        polozhennya = (tank.left_motor.position, tank.right_motor.position)
        if (abs(polozhennya[0] - zaznacheni_polozhennya[0]) > 1 or
                abs(polozhennya[1] - zaznacheni_polozhennya[1]) > 1):
            zaznacheni_polozhennya = polozhennya
            pochatok_zupynky = time.time()
        time.sleep(INTERVAL)
    raise Zavershennya("успіх, 3 с на червоній мітці")


def proyikhaty(do_x, do_y, kurs, misce, napryamok=1):
    vx, vy = VEKTORY_KURSU[kurs]
    while True:
        perevir_chas()
        poza = poza_osi()
        x, y, _ = poza
        zalyshok = napryamok * ((do_x - x) * vx + (do_y - y) * vy)
        if zalyshok <= 0.7:
            zupynka()
            return
        if napryamok > 0:
            if front.distance_centimeters < 12:
                raise Zavershennya("перешкода в коридорі: " + misce)
            perevir_mitku(kurs, misce)
        pryamoyu(napryamok * halma(zalyshok, KRUIZ), kurs, poza, (do_x, do_y))
        time.sleep(INTERVAL)


def perevir_prokhid(nazva):
    vidstan = front.distance_centimeters
    if vidstan <= PORIH_PROIMU:
        raise Zavershennya("прохід перекритий: " + nazva)
    log("передній датчик підтвердив прохід: %s, %.1f см" % (nazva, vidstan))


def zavershyty_hilku(nazva):
    perevireni.append(nazva)
    log("гілку %s перевірено, досягнуто її входу" % nazva)


def do_tupyka(kolonka, kurs, nazva, poperednia_hilka=None):
    global potochna_hilka, os_y
    tsentr = (x_hilky(kolonka), TSENTR_KORYDORU)
    _, vy = VEKTORY_KURSU[kurs]
    if poperednia_hilka is None:
        log("перевіряю " + nazva)
    else:
        log("їду наскрізь із гілки %s у гілку %s" % (poperednia_hilka, nazva))
    while True:
        perevir_chas()
        poza = poza_osi()
        hlybyna = (poza[1] - TSENTR_KORYDORU) * vy
        if poperednia_hilka and hlybyna >= 0:
            zavershyty_hilku(poperednia_hilka)
            poperednia_hilka = None
            potochna_hilka = nazva
            perevir_prokhid(nazva)
            log("перевіряю " + nazva)
        perevir_mitku(kurs, potochna_hilka)
        do_stiny = front.distance_centimeters
        if do_stiny <= VIDSTAN_DO_STINY:
            if hlybyna < 220:
                raise Zavershennya("перешкода до торця гілки %s, глибина %.1f см" % (nazva, hlybyna))
            zupynka()
            # Відома торцева стіна дає опорне вимірювання поздовжньої координати.
            os_y = vy * (MEZHA_KARTY - ZMISCHENNYA_DALEKOMIRA_VID_OSI - front.distance_centimeters)
            break
        if hlybyna > 290:
            raise Zavershennya("не бачу торця гілки: " + nazva)
        shvydkist_bilya_stiny = min(KRUIZ, 35 + 0.65 * max(0, do_stiny - 45))
        pryamoyu(halma(do_stiny - VIDSTAN_DO_STINY, shvydkist_bilya_stiny), kurs, poza, tsentr)
        time.sleep(INTERVAL)

    log("торець гілки %s через %.1f см, мітки не виявлено" % (nazva, hlybyna))


def nazva_hilky(kolonka, kurs):
    ryad = "північ" if kurs == PIVNICH else "південь"
    return "%s %d" % (ryad, kolonka)


def perevir_bichnyi_prokhid(kurs, kurs_hilky, nazva):
    if not BICHNI_DATCHYKY:
        return
    if (kurs + 90) % 360 == kurs_hilky:
        vidstan = ultra_pravo.distance_centimeters
        bik = "праворуч"
    elif (kurs - 90) % 360 == kurs_hilky:
        vidstan = ultra_livo.distance_centimeters
        bik = "ліворуч"
    else:
        return
    if vidstan <= PORIH_PROIMU:
        log("бічний датчик %s: %.1f см, перевірю вхід переднім датчиком" % (bik, vidstan))
        return
    log("бічний датчик підтвердив прохід %s: %s, %.1f см" % (bik, nazva, vidstan))


time.sleep(0.5)
gyro.reset()
ostannya_vidstan = kilometry()
log("старт, спочатку перевіряю гілку, в якій стою")
try:
    de_kolonka = 1
    de_kurs = PIVDEN
    potochna_hilka = nazva_hilky(de_kolonka, PIVDEN)
    log("обрано " + potochna_hilka + ", старт усередині гілки")
    povernuty(PIVDEN)
    do_tupyka(de_kolonka, PIVDEN, potochna_hilka)

    neperevireni = [
        (kolonka, kurs)
        for kolonka in range(1, KILKIST_HILOK + 1)
        for kurs in (PIVNICH, PIVDEN)
        if (kolonka, kurs) != (1, PIVDEN)
    ]
    while neperevireni:
        vidstan, kurs_hilky, kolonka = min([
            (abs(kolonka - de_kolonka) * KROK_MIZH_HILKAMY, kurs, kolonka)
            for kolonka, kurs in neperevireni
        ])
        nova_hilka = nazva_hilky(kolonka, kurs_hilky)
        log("обрано %s, зміщення вздовж поперечного коридору %.0f см" % (nova_hilka, vidstan))
        if vidstan:
            proyikhaty(x_hilky(de_kolonka), TSENTR_KORYDORU, de_kurs, potochna_hilka, napryamok=-1)
            zavershyty_hilku(potochna_hilka)
            potochna_hilka = nova_hilka
            de_kurs = SKHID if kolonka > de_kolonka else ZAKHID
            povernuty(de_kurs)
            proyikhaty(x_hilky(kolonka), TSENTR_KORYDORU, de_kurs, "поперечний коридор")
            perevir_bichnyi_prokhid(de_kurs, kurs_hilky, potochna_hilka)
            povernuty(kurs_hilky)
            perevir_prokhid(potochna_hilka)
            do_tupyka(kolonka, kurs_hilky, potochna_hilka)
        else:
            povernuty(kurs_hilky)
            do_tupyka(kolonka, kurs_hilky, nova_hilka, potochna_hilka)
        neperevireni.remove((kolonka, kurs_hilky))
        de_kolonka, de_kurs = kolonka, kurs_hilky
    proyikhaty(x_hilky(de_kolonka), TSENTR_KORYDORU, de_kurs, potochna_hilka, napryamok=-1)
    zavershyty_hilku(potochna_hilka)
    potochna_hilka = None
except Zavershennya as rez:
    prycho_na = rez.prychyna
else:
    prycho_na = "мітки немає на перевірених гілках"
finally:
    tank.off()

log("повністю перевірені порожні гілки: " + (", ".join(perevireni) or "немає"))
if potochna_hilka and not prycho_na.startswith("успіх"):
    log("незавершена гілка: " + potochna_hilka)
print("Результат:", prycho_na)
print("Час: %.1f с" % (time.time() - pochatok))
