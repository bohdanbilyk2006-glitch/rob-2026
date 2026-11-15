// Робота 10. Нічник на основі демонстраційного скетчу Д6.
// Схема: 5V → фоторезистор → A0 → 10 кОм → GND.
// Вихід D9 (~) → 220 Ом → світлодіод → GND.
// Більше світла зменшує опір фоторезистора та збільшує показ АЦП.

const int SENSOR = A0;
const int LED = 9;

const bool PROPORTSIYNO = true;  // false — релейний режим, true — пропорційний
const int PORIH = 514;          // середина виміряного діапазону для релейного режиму

// Покази АЦП у Tinkercad за найменшої та найбільшої освітленості.
const int NMIN = 54;
const int NMAX = 974;

void setup() {
  pinMode(LED, OUTPUT);
  Serial.begin(9600);
}

void loop() {
  int n = analogRead(SENSOR);                        // 1. відчути (АЦП)

  int pwm;                                           // 2. вирішити
  if (PROPORTSIYNO) {
    pwm = map(n, NMIN, NMAX, 255, 0);                // темніше → яскравіше
    pwm = constrain(pwm, 0, 255);
  } else {
    pwm = (n < PORIH) ? 255 : 0;
  }

  analogWrite(LED, pwm);                             // 3. діяти (ШІМ)

  Serial.print("n = ");
  Serial.print(n);
  Serial.print("   pwm = ");
  Serial.println(pwm);

  delay(100);                                        // крок до наступного «кадру»
}
