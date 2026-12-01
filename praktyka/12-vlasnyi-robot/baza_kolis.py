from ev3dev2.motor import MoveTank, OUTPUT_A, OUTPUT_B, SpeedPercent
from ev3dev2.sensor import INPUT_3
from ev3dev2.sensor.lego import GyroSensor
import time

tank = MoveTank(OUTPUT_A, OUTPUT_B)
gyro = GyroSensor(INPUT_3)
time.sleep(0.5)

TRYVALIST = 1.0          # с — однаково для обох конфігурацій
kuty = []
for i in range(5):
    gyro.reset()
    time.sleep(0.3)
    tank.on(SpeedPercent(20), SpeedPercent(-20))     # поворот на місці праворуч
    time.sleep(TRYVALIST)
    tank.off()
    time.sleep(0.5)                                  # дочекатись зупинки
    kuty.append(gyro.angle)
    print("поворот", i + 1, ":", gyro.angle, "°")
print("середнє:", round(sum(kuty) / len(kuty), 1), "°")
