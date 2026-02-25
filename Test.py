import serial
import time
import sys
import struct


COM_PORT_NUM = 'COM1'
BAUDRATE = 9600
SERIAL_TIMEOUT = 1
serialHandle = 0
serialDataRx = 0
serialDataTx = 0

LV_TO_WAKEUP_FIRST_FRAME =  [0xE2, 0x11, 0x25, 0x46, 0x48]
LV_TO_WAKEUP_SECOND_FRAME = [0xE2, 0x11, 0x26, 0x76, 0x2B]
LV_TO_WAKEUP_THIRD_FRAME =  [0xE2, 0x11, 0x27, 0x66, 0x0A]

def init_serial(com_port_name):
    global serialHandle
    global COM_PORT_NUM
    global BAUDRATE
    global SERIAL_TIMEOUT
    serialHandle = serial.Serial()
    serialHandle.port = str(com_port_name)
    serialHandle.baudrate = BAUDRATE
    serialHandle.timeout = SERIAL_TIMEOUT
    serialHandle.open()
    time.sleep(1)
    print('Opening Serial Port')
    if serialHandle.isOpen():
        print('Port Opened : ' + serialHandle.portstr)



init_serial(COM_PORT_NUM)


if serialHandle.isOpen():
    serialDataRx = serialHandle.read()
    print('Data Rx : ' + (serialDataRx))


    for z in range(len(LV_TO_WAKEUP_FIRST_FRAME)):
        serialHandle.write(struct.pack('>B',LV_TO_WAKEUP_FIRST_FRAME[z]))
        time.sleep(0.01)


    time.sleep(3)


    for z in range(len(LV_TO_WAKEUP_SECOND_FRAME)):
        serialHandle.write(struct.pack('>B',LV_TO_WAKEUP_SECOND_FRAME[z]))
        time.sleep(0.01)

    time.sleep(3)


    for z in range(len(LV_TO_WAKEUP_THIRD_FRAME)):
        serialHandle.write(struct.pack('>B',LV_TO_WAKEUP_THIRD_FRAME[z]))
        time.sleep(0.01)