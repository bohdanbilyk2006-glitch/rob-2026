from ev3dev2.motor import MoveTank, OUTPUT_A, OUTPUT_B, SpeedPercent
from ev3dev2.sensor import INPUT_1, INPUT_2, INPUT_3, INPUT_6, INPUT_7
from ev3dev2.sensor.lego import ColorSensor, GyroSensor, UltrasonicSensor
import time
import math

tank = MoveTank(OUTPUT_A, OUTPUT_B)
color = ColorSensor(INPUT_1)
ultra = UltrasonicSensor(INPUT_2)
gyro = GyroSensor(INPUT_3)
ultra_pravo = UltrasonicSensor(INPUT_6)
ultra_livo = UltrasonicSensor(INPUT_7)

PORIH_PIDHODU = 45
PORIH_MITKY = 67
ZAIZD_CM = 18
DIAMETR_KOLESA = 5.6
LIMIT_MISIYI = 90
PORIH_PROIMU = 75
KRUIZ = 35
VIDSTAN_DO_TSYENTRU = 250
VIDSTAN_PO_KORYDORU = 390
TIMEOUT = {
    "poshuk_vyizdu": 30,
    "do_tsentru": 8,
    "povorot_pravo": 6,
    "poperechnyi_korydor": 35,
    "povorot_livo": 6,
    "poshuk": 30,
    "pidhid": 20,
    "zupynka": 5,
}


def chervone():
    r, g, b = color.rgb
    return 100 * r / (r + g + b) if r + g + b > 0 else 0


def polozhennya_kolis():
    return (tank.left_motor.position + tank.right_motor.position) / 2


def vidstan(start):
    return (polozhennya_kolis() - start) * math.pi * DIAMETR_KOLESA / 360


def pryamo(shvydkist, kurs):
    popravka = max(-8, min(8, 1.5 * (kurs - gyro.angle)))
    tank.on(SpeedPercent(shvydkist + popravka), SpeedPercent(shvydkist - popravka))


def povorot(kurs):
    pomylka = kurs - gyro.angle
    if abs(pomylka) <= 2:
        return True
    shvydkist = max(6, min(20, abs(pomylka) * 0.6))
    if pomylka < 0:
        shvydkist = -shvydkist
    tank.on(SpeedPercent(shvydkist), SpeedPercent(-shvydkist))
    return False


def perekhid(novyi, prychyna):
    global stan, vkhid, pochatok_dilyanky
    tank.off()
    print("%.1f с: %s -> %s (%s)" %
          (time.time() - pochatok, stan, novyi, prychyna))
    stan = novyi
    vkhid = time.time()
    pochatok_dilyanky = polozhennya_kolis()


time.sleep(0.5)
gyro.reset()
pochatok = time.time()
vkhid = pochatok
pochatok_kolis = polozhennya_kolis()
pochatok_dilyanky = pochatok_kolis
stan = "poshuk_vyizdu"
uspikh = False
pochatok_mitky = None
porivnyan = 0
rozbizhnostei = 0
poperednia_rozbizhnist = False
print("Старт: %s. Ліворуч %.1f см, праворуч %.1f см, попереду %.1f см" %
      (stan, ultra_livo.distance_centimeters,
       ultra_pravo.distance_centimeters, ultra.distance_centimeters))

while stan != "gotovo":
    zaraz = time.time()
    r = chervone()

    if zaraz - pochatok >= LIMIT_MISIYI:
        perekhid("gotovo", "ліміт місії 90 с")
        continue
    if zaraz - vkhid >= TIMEOUT[stan]:
        perekhid("gotovo", "таймаут у стані " + stan)
        continue
    if stan not in ("povorot_pravo", "povorot_livo", "zupynka") and ultra.distance_centimeters < 15:
        perekhid("gotovo", "перешкода ближче 15 см")
        continue

    if stan == "poshuk_vyizdu":
        proydeno = vidstan(pochatok_kolis)
        if proydeno >= 160:
            livo = ultra_livo.distance_centimeters
            pravo = ultra_pravo.distance_centimeters
            vidkryto_livo = livo > PORIH_PROIMU
            vidkryto_pravo = pravo > PORIH_PROIMU
            rozbizhnist = vidkryto_livo != vidkryto_pravo
            porivnyan += 1
            if rozbizhnist and not poperednia_rozbizhnist:
                rozbizhnostei += 1
                rishennya = "вихід праворуч" if vidkryto_pravo else "продовжую прямо"
                print("%.1f с: розбіжність %d, ліворуч %.1f см, праворуч %.1f см, %s" %
                      (zaraz - pochatok, rozbizhnostei, livo, pravo, rishennya))
            poperednia_rozbizhnist = rozbizhnist
            # На першому Т-перехресті зовнішня стіна ліворуч, а вихід праворуч.
            if vidkryto_pravo and not vidkryto_livo:
                perekhid("do_tsentru", "вихід праворуч, шлях %.1f см" % proydeno)
                continue
        pryamo(KRUIZ, 0)

    elif stan == "do_tsentru":
        # Датчик бачить край проїзду раніше, ніж вісь робота доходить до його середини.
        if vidstan(pochatok_kolis) >= VIDSTAN_DO_TSYENTRU:
            perekhid("povorot_pravo", "вісь у поперечному коридорі")
        else:
            pryamo(22, 0)

    elif stan == "povorot_pravo":
        if povorot(90):
            perekhid("poperechnyi_korydor", "поворот за гіроскопом %.1f°" % gyro.angle)

    elif stan == "poperechnyi_korydor":
        proydeno = vidstan(pochatok_dilyanky)
        if proydeno >= VIDSTAN_PO_KORYDORU:
            perekhid("povorot_livo", "досягнуто гілки за одометрією %.1f см" % proydeno)
        else:
            pryamo(KRUIZ if proydeno < VIDSTAN_PO_KORYDORU - 35 else 17, 90)

    elif stan == "povorot_livo":
        if povorot(0):
            perekhid("poshuk", "в’їзд у гілку, курс %.1f°" % gyro.angle)

    elif stan == "poshuk":
        if r >= PORIH_PIDHODU:
            perekhid("pidhid", "частка червоного %.1f%%" % r)
        else:
            pryamo(KRUIZ if vidstan(pochatok_dilyanky) < 200 else 10, 0)

    elif stan == "pidhid":
        # Відлік 18 см починається лише після виявлення червоної мітки.
        if pochatok_mitky is None and r >= PORIH_MITKY:
            pochatok_mitky = polozhennya_kolis()
            print("%.1f с: мітку знайдено, заїжджаю на 18 см" % (zaraz - pochatok))
        proydeno = 0 if pochatok_mitky is None else vidstan(pochatok_mitky)
        if proydeno >= ZAIZD_CM:
            perekhid("zupynka", "заїзд %.1f см; червоне %.1f%%" % (proydeno, r))
        else:
            pryamo(4, 0)

    elif stan == "zupynka":
        if r < PORIH_MITKY:
            perekhid("gotovo", "мітку втрачено під час зупинки")
        elif zaraz - vkhid >= 3:
            uspikh = True
            perekhid("gotovo", "3 с на мітці")

    time.sleep(0.02)

tank.off()
print("Датчики на пошуку виходу: порівнянь %d, епізодів розбіжності %d" %
      (porivnyan, rozbizhnostei))
print("Результат:", "успіх" if uspikh else "не виконано")
print("Час: %.1f с" % (time.time() - pochatok))
