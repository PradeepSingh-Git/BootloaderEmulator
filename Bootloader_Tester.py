#-------------------------------------------------------------------------------
# Name:        Bootloader Tester Ver1.0
# Purpose:
#
# Author:      Pradeep Singh
#
# Created:     25/07/2016
# Copyright:   (c) Pradeep Singh 2016
# Licence:     <your licence>
#-------------------------------------------------------------------------------

import serial
import time
from Tkinter import *
import ttk
import tkMessageBox
import random
import struct
from tkFont import Font
import traceback
import sys
import glob
import thread
import tkFileDialog
from binascii import unhexlify



COM_PORT_NUM = 'COM1'
BAUDRATE = 9600
SERIAL_TIMEOUT = 1
serialHandle = 0
serialDataRx = 0
serialDataTx = 0

WAKEUP_HEADER = 0xE3
ACK = 0xFC
NACK = 0xED
IDENTIFY = 'I'
READ = 'R'
WRITE = 'W'
ERASE = 'E'

ERASE_APPLICATION_START_SECTOR = 0x0E00
ERASE_APPLICATION_END_SECTOR = 0x1FCF


LV_TO_WAKEUP_FIRST_FRAME =  [0xE1, 0xE1, 0x00, 0x01, 0xF1, 0xBE]
LV_TO_WAKEUP_SECOND_FRAME = [0xE1, 0xE1, 0x01, 0x01, 0xC2, 0x8F]
LV_TO_WAKEUP_THIRD_FRAME =  [0xE1, 0xE1, 0x02, 0x01, 0x97, 0xDC]

LV_TO_WAKEUP_FRAME = [0xE1, 0xE1, 0x00, 0x01, 0xF1, 0xBE, 0xE1, 0xE1, 0x01, 0x01, 0xC2, 0x8F, 0xE1, 0xE1, 0x02, 0x01, 0x97, 0xDC]

# LV_TO_WAKEUP_FRAME = "E1E10001F1BEE1E10101C28FE1E1020197DC"


establishConnTaskFlag = 0
abortConnTaskFlag = 0
identifyTaskFlag = 0
readTaskFlag = 0
writeTaskFlag = 0
eraseSectorTaskFlag = 0
eraseApplicationTaskFlag = 0
flashFileTaskFlag = 0

root_after_id = None

APPLICATION_PRESENT = 0
APPLICATION_NOT_PRESENT = 0
handshaking_successful = 0

ackRxData = 0
ackRxCounter = 0
index = 0
string_bootLoaderVer = ''
string_StartAddr = 0
string_EndAddr = 0
_StartAddrHighByte = 0
_StartAddrLowByte = 0
_EndAddrHighByte = 0
_EndAddrLowByte = 0
_BlockSize = ''
string_DataRx = ''
readByteFrmSlave = ''
connectionSuccessful = 0
writeDataRandoms_hex = []
writeDataRandoms = []
readByteCount = 0
WriteBytesIndex = 0
WriteBytesCRC = 0
TotalStartAddr = 0
EraseApplicationSectorIndex = 0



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



def get_serial_ports():
    """ Lists serial port names

        :raises EnvironmentError:
            On unsupported or unknown platforms
        :returns:
            A list of the serial ports available on the system
    """
    if sys.platform.startswith('win'):
        ports = ['COM%s' % (i + 1) for i in range(256)]
    elif sys.platform.startswith('linux') or sys.platform.startswith('cygwin'):
        # this excludes your current terminal "/dev/tty"
        ports = glob.glob('/dev/tty[A-Za-z]*')
    elif sys.platform.startswith('darwin'):
        ports = glob.glob('/dev/tty.*')
    else:
        raise EnvironmentError('Unsupported platform')

    result = []
    for port in ports:
        try:
            s = serial.Serial(port)
            s.close()
            result.append(port)
        except (OSError, serial.SerialException):
            pass
    return result




def err_MessageBox(err_type):
    if err_type == 1:
        tkMessageBox.showinfo("Error!", "'Start Address Of Block' and 'Size Of Block' can't be left empty")
    elif err_type == 2:
        tkMessageBox.showinfo("Error!", "Oops! Please enter valid value in text field.")
    elif err_type == 3:
        tkMessageBox.showinfo("Error!", "'Start Address Of Block' can't be left empty")
    elif err_type == 4:
        tkMessageBox.showinfo("Error!", "Please select a S19 file to be flashed.")
    elif err_type == 5:
        tkMessageBox.showinfo("Error!", "S19 file selected is not valid.")


    buttonIdentify.config(state='normal')
    buttonRead.config(state='normal')
    buttonWrite.config(state='normal')
    buttonEraseSector.config(state='normal')
    buttonEraseApplication.config(state='normal')

def identifyCallback(event):
    global index
    global identifyTaskFlag
    global ackRxCounter
    global connectionSuccessful
    global APPLICATION_NOT_PRESENT

    if connectionSuccessful == 1 and (APPLICATION_NOT_PRESENT == 1):
        ackRxCounter = 0
        identifyTaskFlag = 1

        textRxBootVersion.config(state='normal')
        textRxBootVersion.delete(0, END)
        textRxBootVersion.config(state='readonly')

        textRxStartAddress.config(state='normal')
        textRxStartAddress.delete(0, END)
        textRxStartAddress.config(state='readonly')

        textRxEndAddress.config(state='normal')
        textRxEndAddress.delete(0, END)
        textRxEndAddress.config(state='readonly')


        labelOutputConsole.insert(index, ' ')
        index += 1
        labelOutputConsole.insert(index, '----------------- Identify Operation In Progress -----------------')
        index += 1

        buttonIdentify.config(state='disabled')
        buttonRead.config(state='disabled')
        buttonWrite.config(state='disabled')
        buttonEraseSector.config(state='disabled')
        buttonEraseApplication.config(state='disabled')

        if identifyTaskFlag ==1:
            thread.start_new_thread( IdentifyTask,("Thread-Identification",) )

def readCallback(event):
    global index
    global readTaskFlag
    global ackRxCounter
    global connectionSuccessful
    global readByteFrmSlave
    global readByteCount
    global APPLICATION_NOT_PRESENT

    readByteFrmSlave = ''
    readByteCount = 0

    if connectionSuccessful == 1 and (APPLICATION_NOT_PRESENT == 1):
        if (textBlockStartAddress.get() != '' and textBlockSize.get() != ''):
            ackRxCounter = 0
            readTaskFlag = 1
            labelOutputConsole.insert(index, ' ')
            index += 1
            labelOutputConsole.insert(index, '----------------- Read Operation In Progress -----------------')
            index += 1

            buttonIdentify.config(state='disabled')
            buttonRead.config(state='disabled')
            buttonWrite.config(state='disabled')
            buttonEraseSector.config(state='disabled')
            buttonEraseApplication.config(state='disabled')

            if readTaskFlag ==1:
                thread.start_new_thread( ReadTask,("Thread-Read",) )
        else:
            err_MessageBox(1)

def writeCallback(event):
    global index
    global writeTaskFlag
    global ackRxCounter
    global connectionSuccessful
    global writeDataRandoms_hex
    global writeDataRandoms
    global WriteBytesIndex
    global TotalStartAddr
    global APPLICATION_NOT_PRESENT

    if connectionSuccessful == 1 and (APPLICATION_NOT_PRESENT == 1):
        if (textBlockStartAddress.get() != '' and textBlockSize.get() != ''):
            WriteBytesIndex = 0
            WriteBytesCRC = 0
            ackRxCounter = 0
            writeTaskFlag = 1
            TotalStartAddr = int(textBlockStartAddress.get(),16)
            index += 1
            labelOutputConsole.insert(index, ' ')
            index += 1
            labelOutputConsole.insert(index, '----------------- Write Operation In Progress -----------------')
            #serialHandle.write('W')
            index += 1

            buttonIdentify.config(state='disabled')
            buttonRead.config(state='disabled')
            buttonWrite.config(state='disabled')
            buttonEraseSector.config(state='disabled')
            buttonEraseApplication.config(state='disabled')

            try:
                del writeDataRandoms[:]
                del writeDataRandoms_hex[:]

                totalSamples = int(textBlockSize.get())


                if totalSamples > 256:
                    temp_DataRandoms_hex = []
                    for z in range(totalSamples/256):
                        writeDataRandoms = random.sample(xrange(256), 256)
                        temp_DataRandoms_hex = [hex(x) for x in writeDataRandoms]
                        writeDataRandoms_hex = writeDataRandoms_hex + temp_DataRandoms_hex

                    if(totalSamples%256):
                        writeDataRandoms = random.sample(xrange(256), (totalSamples%256))
                        temp_DataRandoms_hex = [hex(x) for x in writeDataRandoms]
                        writeDataRandoms_hex = writeDataRandoms_hex + temp_DataRandoms_hex

                else:
                    writeDataRandoms = random.sample(xrange(256), totalSamples)
                    writeDataRandoms_hex = [hex(x) for x in writeDataRandoms]

            except:
                writeTaskFlag = 0
                err_MessageBox(2)

            if writeTaskFlag ==1:
                thread.start_new_thread( WriteTask,("Thread-Write",) )
        else:
            err_MessageBox(1)

def eraseSectorCallback(event):
    global index
    global eraseSectorTaskFlag
    global ackRxCounter
    global connectionSuccessful
    global APPLICATION_NOT_PRESENT

    if connectionSuccessful == 1 and (APPLICATION_NOT_PRESENT == 1):
        if (textEraseBlockStartAddress.get() != ''):
            ackRxCounter = 0
            eraseSectorTaskFlag = 1
            labelOutputConsole.insert(index, ' ')
            index += 1
            labelOutputConsole.insert(index, '----------------- Erase Operation In Progress -----------------')
            index += 1

            buttonIdentify.config(state='disabled')
            buttonRead.config(state='disabled')
            buttonWrite.config(state='disabled')
            buttonEraseSector.config(state='disabled')
            buttonEraseApplication.config(state='disabled')

            if eraseSectorTaskFlag ==1:
                thread.start_new_thread( EraseTask,("Thread-EraseSector",) )
        else:
            err_MessageBox(3)


def eraseApplicationCallback(event):
    global index
    global eraseApplicationTaskFlag
    global ackRxCounter
    global connectionSuccessful
    global EraseApplicationSectorIndex
    global TotalStartAddr
    global APPLICATION_NOT_PRESENT

    if connectionSuccessful == 1 and (APPLICATION_NOT_PRESENT == 1):
        ackRxCounter = 0
        eraseApplicationTaskFlag = 1
        EraseApplicationSectorIndex = 0
        TotalStartAddr = int(ERASE_APPLICATION_START_SECTOR)
        labelOutputConsole.insert(index, ' ')
        index += 1
        labelOutputConsole.insert(index, '----------------- Erase Application Area Operation In Progress -----------------')
        index += 1

        buttonIdentify.config(state='disabled')
        buttonRead.config(state='disabled')
        buttonWrite.config(state='disabled')
        buttonEraseSector.config(state='disabled')
        buttonEraseApplication.config(state='disabled')

        if eraseApplicationTaskFlag ==1:
            thread.start_new_thread( EraseApplicationTask,("Thread-EraseApplication",) )


def establishConnCallback(event):
    print('Establish Connection button pressed')

    global index
    global establishConnTaskFlag
    global ackRxCounter
    global ackRxData

    init_serial(dropdownComList.get())

    ackRxCounter = 0
    ackRxData = 0
    establishConnTaskFlag = 1
    labelOutputConsole.insert(index, ' ')
    index += 1
    labelOutputConsole.insert(index, '----------------- Establishing Connection with Slave -----------------')
    index += 1
    labelOutputConsole.insert(index, 'Waiting for Acknowledgment from Slave ......')
    index += 1

    if establishConnTaskFlag ==1:
        thread.start_new_thread( EstablishConnectionTask,("Thread-EstablishConnection",) )


def abortConnCallback(event):
    global connectionSuccessful
    global establishConnTaskFlag
    global identifyTaskFlag
    global readTaskFlag
    global writeTaskFlag
    global eraseSectorTaskFlag
    global eraseApplicationTaskFlag
    global flashFileTaskFlag
    global index
    global APPLICATION_NOT_PRESENT
    global APPLICATION_PRESENT


    if (connectionSuccessful == 1):

        connectionSuccessful = 0
        establishConnTaskFlag = 0
        identifyTaskFlag = 0
        readTaskFlag = 0
        writeTaskFlag = 0
        eraseSectorTaskFlag = 0
        eraseApplicationTaskFlag = 0
        flashFileTaskFlag = 0
        APPLICATION_NOT_PRESENT = 0
        APPLICATION_PRESENT = 0

        print('Abort Connection button pressed')
        index += 1
        labelOutputConsole.insert(index, ' ')
        index += 1
        labelOutputConsole.insert(index, '----------------- Aborting Connection with Slave -----------------')
        index += 1

        labelOutputConsole.yview(END)

        root.after_cancel(EstablishConnectionTask)
        root.after_cancel(IdentifyTask)
        root.after_cancel(ReadTask)
        root.after_cancel(WriteTask)
        root.after_cancel(EraseTask)
        root.after_cancel(FlashFileTask)
        time.sleep(0.25)
        serialHandle.close()

        buttonAbortConn.config(state='disabled')
        buttonBrowseFile.config(state='disabled')
        buttonFlashFile.config(state='disabled')
        buttonIdentify.config(state='disabled')
        buttonRead.config(state='disabled')
        buttonWrite.config(state='disabled')
        buttonEraseSector.config(state='disabled')
        buttonEraseApplication.config(state='disabled')

        labelOutputConsole.insert(index, 'Connection aborted with Slave Successfully !!!')
        index += 1

        labelOutputConsole.yview(END)


def clearConsoleCallback(event):

    print('Clear Console button pressed')
    labelOutputConsole.delete(0, END)


def flashFileCallback(event):
    global index
    global connectionSuccessful
    global flashFileTaskFlag

    if connectionSuccessful == 1:

        print('Flash S-Rec File button pressed ...')

        buttonBrowseFile.config(state='disabled')
        buttonFlashFile.config(state='disabled')
        buttonIdentify.config(state='disabled')
        buttonRead.config(state='disabled')
        buttonWrite.config(state='disabled')
        buttonEraseSector.config(state='disabled')
        buttonEraseApplication.config(state='disabled')


        flashFileTaskFlag = 1
        labelOutputConsole.insert(index, ' ')
        index += 1
        labelOutputConsole.insert(index, '----------------- FLASH S-Record FILE-----------------')
        index += 1

        if flashFileTaskFlag ==1:
            thread.start_new_thread( FlashFileTask,("Thread-FlashFile",) )




def browsefunc():
    filename = tkFileDialog.askopenfilename()

    print filename

    if (filename != "") and (".s19" in filename):
        textBrowseFilePath.delete(0, END)
        textBrowseFilePath.insert(0,filename)
    else:
        err_MessageBox(4)




#-------------------Initialize and Open Com Port --------------------------------------
#init_serial()

#-------------------Start of GUI Creation --------------------------------------
root = Tk()
root.title('Bootloader Tester Ver1.0')
root.iconbitmap('Porter_icon.ico')

parentFrame = Frame(root,width=500,height=50)
parentFrame.pack(fill=BOTH)

#EstablishComm frame contains widgets related to Starting and stopping Serial Communication
establishCommFrame = Frame(parentFrame,borderwidth=2,width=500,height=50,relief=GROOVE)
establishCommFrame.pack(fill=BOTH,padx=5,pady=5)

#FlashFile frame contains widgets related to Flashing S-rec File
flashFileFrame = Frame(parentFrame,borderwidth=2,width=500,height=50,relief=GROOVE)
flashFileFrame.pack(fill=BOTH,padx=5,pady=5)

#First frame contains widgets related to Identification operation
firstFrame = Frame(parentFrame,borderwidth=2,width=500,height=200,relief=GROOVE)
firstFrame.pack(fill=BOTH,padx=5,pady=5)


#Second frame contains widgets related to Read/Write/Erase operation
secondFrame = Frame(parentFrame,borderwidth=2,width=500,height=100,relief=GROOVE)
secondFrame.pack(fill=BOTH,padx=5,pady=5)


#Third frame is like a console output that Shows data received or transmitted
thirdFrame = Frame(parentFrame,borderwidth=2,width=500,height=100,relief=GROOVE)
thirdFrame.pack(side=BOTTOM,fill=BOTH,padx=5,pady=5)

#Fourth frame
fourthFrame = Frame(parentFrame,borderwidth=2,width=500,height=50,relief=GROOVE)
fourthFrame.pack(fill=BOTH,padx=5,pady=5)

#Fifth frame
fifthFrame = Frame(parentFrame,borderwidth=2,width=500,height=50,relief=GROOVE)
fifthFrame.pack(fill=BOTH,padx=5,pady=5)


#----------------Widgets of Third frame : Output Console -----------------------
scrollbar = Scrollbar(thirdFrame)
labelOutputConsole = Listbox(thirdFrame,width=80, height=20,fg='green',bg='black',yscrollcommand=scrollbar.set)
scrollbar.config(command=labelOutputConsole.yview)
scrollbar.pack(side=RIGHT, fill=Y)
labelOutputConsole.pack(fill=BOTH,expand=True)
#-------------------------------------------------------------------------------


#----------Widgets of Establish Serial Communication frame -----------------
labelCom = Label(establishCommFrame,text='Select COM port :')
ComListVar = StringVar()
dropdownComList = ttk.Combobox(establishCommFrame,width=10,textvariable=ComListVar)
buttonEstablishConn = ttk.Button(establishCommFrame,width=23,text='Connect')
buttonAbortConn = ttk.Button(establishCommFrame,width=23,text='Abort')

#dropdownComList['values'] = ('X', 'Y', 'Z')
dropdownComList['values'] = get_serial_ports()
dropdownComList.current(0)


buttonEstablishConn.bind('<ButtonRelease-1>',establishConnCallback)
buttonAbortConn.bind('<ButtonRelease-1>',abortConnCallback)

labelCom.grid(row=0,column=0,sticky=W,padx=4,pady=4)
dropdownComList.grid(row=0,column=1,sticky=W,padx=4,pady=4)
buttonEstablishConn.grid(row=0,column=2,sticky=W,padx=4,pady=4)
buttonAbortConn.grid(row=0,column=3,sticky=W,padx=4,pady=4)
#-------------------------------------------------------------------------------



#----------Widgets of Flash File frame -----------------
textBrowseFilePath = Entry(flashFileFrame,width=50)
buttonBrowseFile = ttk.Button(flashFileFrame,width=15,text='Browse')
buttonFlashFile = ttk.Button(flashFileFrame,width=15,text='Flash S-Rec File')


buttonBrowseFile = ttk.Button(flashFileFrame, text="Browse", command=browsefunc)
buttonFlashFile.bind('<ButtonRelease-1>',flashFileCallback)


textBrowseFilePath.grid(row=0,column=0,sticky=W,padx=4,pady=4)
buttonBrowseFile.grid(row=0,column=1,sticky=W,padx=4,pady=4)
buttonFlashFile.grid(row=0,column=2,sticky=W,padx=4,pady=4)

#buttonBrowseFile.pack(side=LEFT,fill=BOTH,padx=5,pady=5)
#buttonFlashFile.pack(side=RIGHT,fill=BOTH,padx=5,pady=5)
#-------------------------------------------------------------------------------



#----------Widgets of First frame : Identification Operation--------------------

labelBootVersion = Label(firstFrame,text='Bootloader Version :       ')
labelStartAddress = Label(firstFrame,text='Start Address : ')
labelEndAddress = Label(firstFrame,text='End Address : ')
textRxBootVersion = Entry(firstFrame)
textRxBootVersion.config(state='readonly')
textRxStartAddress = Entry(firstFrame)
textRxStartAddress.config(state='readonly')
textRxEndAddress = Entry(firstFrame)
textRxEndAddress.config(state='readonly')
#labelEmpty = Label(firstFrame,text='        ')
buttonIdentify = ttk.Button(firstFrame,width=30,text='Identify')
buttonIdentify.bind('<ButtonRelease-1>',identifyCallback)


labelBootVersion.grid(row=0,column=0,sticky=W,padx=4,pady=4)
labelStartAddress.grid(row=1,column=0,sticky=W,padx=4,pady=4)
labelEndAddress.grid(row=2,column=0,sticky=W,padx=4,pady=4)
textRxBootVersion.grid(row=0,column=1,padx=4,pady=4)
textRxStartAddress.grid(row=1,column=1,padx=4,pady=4)
textRxEndAddress.grid(row=2,column=1,padx=4,pady=4)
#labelEmpty.grid(row=1,column=2)
buttonIdentify.grid(row=1,column=2,padx=4,pady=4)

#-------------------------------------------------------------------------------


#----------Widgets of Second frame : Read/Write-----------------

labelBlockStartAddress = Label(secondFrame,text='Start Address Of Block : ')
labelBlockSize = Label(secondFrame,text='No.of Bytes : ')
textBlockStartAddress = Entry(secondFrame)
textBlockSize = Entry(secondFrame)
buttonRead = ttk.Button(secondFrame,width=30,text='Read')
buttonWrite = ttk.Button(secondFrame,width=30,text='Write')

buttonRead.bind('<ButtonRelease-1>',readCallback)
buttonWrite.bind('<ButtonRelease-1>',writeCallback)


labelBlockStartAddress.grid(row=0,column=0,sticky=W,padx=4,pady=4)
labelBlockSize.grid(row=1,column=0,sticky=W,padx=4,pady=4)
textBlockStartAddress.grid(row=0,column=1,padx=4,pady=4)
textBlockSize.grid(row=1,column=1,padx=4,pady=4)
#buttonRead.grid(row=2,column=0,padx=4,pady=4)
#buttonWrite.grid(row=2,column=1,padx=4,pady=4)
buttonRead.grid(row=0,column=2,padx=4,pady=4)
buttonWrite.grid(row=1,column=2,padx=4,pady=4)


#-------------------------------------------------------------------------------

#----------Widgets for Erase Operation -----------------
labelEraseBlockStartAddress = Label(fourthFrame,text='Start Address Of Block : ')
textEraseBlockStartAddress = Entry(fourthFrame)
buttonEraseSector = ttk.Button(fourthFrame,width=15,text='Erase Sector')
buttonEraseSector.bind('<ButtonRelease-1>',eraseSectorCallback)
buttonEraseApplication = ttk.Button(fourthFrame,width=15,text='Erase Appl.')
buttonEraseApplication.bind('<ButtonRelease-1>',eraseApplicationCallback)

labelEraseBlockStartAddress.grid(row=0,column=0,sticky=W,padx=4,pady=4)
textEraseBlockStartAddress.grid(row=0,column=1,padx=4,pady=4)
buttonEraseSector.grid(row=0,column=2,padx=4,pady=4)
buttonEraseApplication.grid(row=0,column=3,padx=4,pady=4)
#-------------------------------------------------------------------------------


#----------Widgets of Clear Console frame : Clear Console data -----------------
buttonClearConsole = ttk.Button(fifthFrame,width=80,text='Clear Console')
buttonClearConsole.bind('<ButtonRelease-1>',clearConsoleCallback)
buttonClearConsole.grid(row=0,column=0,padx=4,pady=4)
#-------------------------------------------------------------------------------

#Disable all other button until Connection with Slave is established
buttonAbortConn.config(state='disabled')
buttonBrowseFile.config(state='disabled')
buttonFlashFile.config(state='disabled')
buttonIdentify.config(state='disabled')
buttonRead.config(state='disabled')
buttonWrite.config(state='disabled')
buttonEraseSector.config(state='disabled')
buttonEraseApplication.config(state='disabled')
buttonClearConsole.config(state='disabled')



crctab = [0x0000, 0x1021, 0x2042, 0x3063, 0x4084, 0x50A5, 0x60C6, 0x70E7,0x8108, 0x9129, 0xA14A, 0xB16B, 0xC18C, 0xD1AD, 0xE1CE, 0xF1EF,0x1231, 0x0210, 0x3273, 0x2252, 0x52B5, 0x4294, 0x72F7, 0x62D6,0x9339, 0x8318, 0xB37B, 0xA35A, 0xD3BD, 0xC39C, 0xF3FF, 0xE3DE,0x2462, 0x3443, 0x0420, 0x1401, 0x64E6, 0x74C7, 0x44A4, 0x5485,0xA56A, 0xB54B, 0x8528, 0x9509, 0xE5EE, 0xF5CF, 0xC5AC, 0xD58D,0x3653, 0x2672, 0x1611, 0x0630, 0x76D7, 0x66F6, 0x5695, 0x46B4,0xB75B, 0xA77A, 0x9719, 0x8738, 0xF7DF, 0xE7FE, 0xD79D, 0xC7BC,0x48C4, 0x58E5, 0x6886, 0x78A7, 0x0840, 0x1861, 0x2802, 0x3823,0xC9CC, 0xD9ED, 0xE98E, 0xF9AF, 0x8948, 0x9969, 0xA90A, 0xB92B,0x5AF5, 0x4AD4, 0x7AB7, 0x6A96, 0x1A71, 0x0A50, 0x3A33, 0x2A12,0xDBFD, 0xCBDC, 0xFBBF, 0xEB9E, 0x9B79, 0x8B58, 0xBB3B, 0xAB1A,0x6CA6, 0x7C87, 0x4CE4, 0x5CC5, 0x2C22, 0x3C03, 0x0C60, 0x1C41,0xEDAE, 0xFD8F, 0xCDEC, 0xDDCD, 0xAD2A, 0xBD0B, 0x8D68, 0x9D49,0x7E97, 0x6EB6, 0x5ED5, 0x4EF4, 0x3E13, 0x2E32, 0x1E51, 0x0E70,0xFF9F, 0xEFBE, 0xDFDD, 0xCFFC, 0xBF1B, 0xAF3A, 0x9F59, 0x8F78,0x9188, 0x81A9, 0xB1CA, 0xA1EB, 0xD10C, 0xC12D, 0xF14E, 0xE16F,0x1080, 0x00A1, 0x30C2, 0x20E3, 0x5004, 0x4025, 0x7046, 0x6067,0x83B9, 0x9398, 0xA3FB, 0xB3DA, 0xC33D, 0xD31C, 0xE37F, 0xF35E,0x02B1, 0x1290, 0x22F3, 0x32D2, 0x4235, 0x5214, 0x6277, 0x7256,0xB5EA, 0xA5CB, 0x95A8, 0x8589, 0xF56E, 0xE54F, 0xD52C, 0xC50D,0x34E2, 0x24C3, 0x14A0, 0x0481, 0x7466, 0x6447, 0x5424, 0x4405,0xA7DB, 0xB7FA, 0x8799, 0x97B8, 0xE75F, 0xF77E, 0xC71D, 0xD73C,0x26D3, 0x36F2, 0x0691, 0x16B0, 0x6657, 0x7676, 0x4615, 0x5634,0xD94C, 0xC96D, 0xF90E, 0xE92F, 0x99C8, 0x89E9, 0xB98A, 0xA9AB,0x5844, 0x4865, 0x7806, 0x6827, 0x18C0, 0x08E1, 0x3882, 0x28A3,0xCB7D, 0xDB5C, 0xEB3F, 0xFB1E, 0x8BF9, 0x9BD8, 0xABBB, 0xBB9A,0x4A75, 0x5A54, 0x6A37, 0x7A16, 0x0AF1, 0x1AD0, 0x2AB3, 0x3A92,0xFD2E, 0xED0F, 0xDD6C, 0xCD4D, 0xBDAA, 0xAD8B, 0x9DE8, 0x8DC9,0x7C26, 0x6C07, 0x5C64, 0x4C45, 0x3CA2, 0x2C83, 0x1CE0, 0x0CC1,0xEF1F, 0xFF3E, 0xCF5D, 0xDF7C, 0xAF9B, 0xBFBA, 0x8FD9, 0x9FF8,0x6E17, 0x7E36, 0x4E55, 0x5E74, 0x2E93, 0x3EB2, 0x0ED1, 0x1EF0]

def CalcCRC_OneData(data,crc):
    tmp_crc=(crc>>8)^data
    crc=(crc<<8)^crctab[tmp_crc]
    return (crc & 0xFFFF)




def FlashFileTask(threadName):
    global serialDataRx
    global ACK
    global NACK
    global ackRxCounter
    global ackRxData
    global _StartAddrHighByte
    global _StartAddrLowByte
    global _BlockSize
    global index
    global eraseApplicationTaskFlag
    global flashFileTaskFlag
    global APPLICATION_NOT_PRESENT
    global APPLICATION_PRESENT
    global handshaking_successful

    handshaking_successful = 0
    ackRxCounter = 0


    File = textBrowseFilePath.get()

    if(File != ""):
        StringHeader = ""
        StringFirstDataLine = ""

        FlashFile_Obj = open(File,'r')
        StringHeader = FlashFile_Obj.readline()
        StringFirstDataLine = FlashFile_Obj.readline()
        FlashFile_Obj.close()


        if ("S0" in StringHeader) and ("S1" in StringFirstDataLine):

            FlashFile_Obj = open(File,'r')

            labelOutputConsole.insert(index, 'Jumping to bootloader.......' )
            index += 1
            labelOutputConsole.yview(END)


            if(APPLICATION_NOT_PRESENT == 1):
                while(handshaking_successful == 0):
                    if serialHandle.isOpen():
                        serialDataRx = serialHandle.read()
                        print('Data Rx : ' + (serialDataRx))

                        if (serialDataRx != ''):
                            ackRxData = hex(struct.unpack('<B', serialDataRx)[0])
                            print(ackRxData)

                        if (ackRxData == hex(ACK) and ackRxCounter == 0):
                            labelOutputConsole.insert(index, 'Acknowledgment received from Slave : ' + ackRxData)
                            index += 1
                            ackRxCounter += 1
                            serialHandle.write(struct.pack('>B',ACK))
                            time.sleep(0.01)
                            labelOutputConsole.insert(index, 'Acknowledgment sent to Slave : ' + hex(ACK))
                            index += 1

                        elif (ackRxData == hex(ACK) and ackRxCounter == 1):
                            labelOutputConsole.insert(index, 'Acknowledgment received from Slave : ' + ackRxData)
                            index += 1
                            labelOutputConsole.insert(index, ' ')
                            index += 1
                            ackRxCounter += 1
                            time.sleep(0.200)
                        elif (serialDataRx == "" and ackRxCounter == 2):
                            handshaking_successful = 1


            elif(APPLICATION_PRESENT == 1):
                send_frames = 0
                while(handshaking_successful == 0):
                    if serialHandle.isOpen():

                        if(send_frames == 0):


                            labelOutputConsole.insert(index, 'Send LV TO WAKEUP Frame : ')
                            index += 1
                            labelOutputConsole.insert(index, LV_TO_WAKEUP_FRAME)
                            index += 1

                            for t in range(0,6):
                                for z in range(len(LV_TO_WAKEUP_FRAME)):
                                    serialHandle.write(struct.pack('>B',LV_TO_WAKEUP_FRAME[z]))
                                    #time.sleep(0.01)
                                print "Try %s" %t
                                time.sleep(2)




#                             labelOutputConsole.insert(index, 'Send First Frame : ')
#                             index += 1
#                             labelOutputConsole.insert(index, LV_TO_WAKEUP_FIRST_FRAME)
#                             index += 1
#                             for z in range(len(LV_TO_WAKEUP_FIRST_FRAME)):
#                                 serialHandle.write(struct.pack('>B',LV_TO_WAKEUP_FIRST_FRAME[z]))
#                                 time.sleep(0.01)
#
#                             #time.sleep(1)
#
#                             labelOutputConsole.insert(index, 'Send Second Frame : ' )
#                             index += 1
#                             labelOutputConsole.insert(index, LV_TO_WAKEUP_SECOND_FRAME)
#                             index += 1
#                             for z in range(len(LV_TO_WAKEUP_SECOND_FRAME)):
#                                 serialHandle.write(struct.pack('>B',LV_TO_WAKEUP_SECOND_FRAME[z]))
#                                 time.sleep(0.01)
#
#                             #time.sleep(1)
#
#                             labelOutputConsole.insert(index, 'Send Third Frame : ')
#                             index += 1
#                             labelOutputConsole.insert(index, LV_TO_WAKEUP_THIRD_FRAME)
#                             index += 1
#                             for z in range(len(LV_TO_WAKEUP_THIRD_FRAME)):
#                                 serialHandle.write(struct.pack('>B',LV_TO_WAKEUP_THIRD_FRAME[z]))
#                                 time.sleep(0.01)

                            send_frames = 1

                            time.sleep(2)


                        if(send_frames == 1):
                            serialDataRx = serialHandle.read()
                            print('Data Rx : ' + (serialDataRx))

                            if (serialDataRx != ''):
                                ackRxData = hex(struct.unpack('<B', serialDataRx)[0])
                                print(ackRxData)

                            if (ackRxData == hex(ACK) and ackRxCounter == 0):
                                labelOutputConsole.insert(index, 'Acknowledgment received from Slave : ' + ackRxData)
                                index += 1
                                ackRxCounter += 1
                                serialHandle.write(struct.pack('>B',ACK))
                                time.sleep(0.01)
                                labelOutputConsole.insert(index, 'Acknowledgment sent to Slave : ' + hex(ACK))
                                index += 1

                            elif (ackRxData == hex(ACK) and ackRxCounter == 1):
                                labelOutputConsole.insert(index, 'Acknowledgment received from Slave : ' + ackRxData)
                                index += 1
                                labelOutputConsole.insert(index, ' ')
                                index += 1
                                ackRxCounter += 1
                                time.sleep(0.200)
                            elif (serialDataRx == "" and ackRxCounter == 2):
                                handshaking_successful = 1


            labelOutputConsole.yview(END)
            time.sleep(2)

            if(handshaking_successful == 1):

                labelOutputConsole.insert(index, 'Erasing Application Area.......' )
                index += 1
                eraseApplicationTaskFlag = 1
                FlashEraseApplicationTask()

                while(eraseApplicationTaskFlag == 1):
                    print "Erase in progress"
                else:

                    labelOutputConsole.insert(index, ' ' )
                    index += 1
                    labelOutputConsole.insert(index, 'Flashing Started.......' )
                    index += 1
                    labelOutputConsole.yview(END)

                    tempcrc = 0xFFFF
                    _StartAddr = 0

                    for line in FlashFile_Obj:
                        currentLine = line

                        if currentLine[0] == "S" and currentLine[1] == "1":
                            print "------------------------------------------------------------------------------------"
                            #Get StartAddress
                            byteHex_str = '0x'+ currentLine[4] + currentLine[5]+ currentLine[6] + currentLine[7]
                            byteInt = int(byteHex_str, 16)
                            _StartAddr = byteInt
                            print("Start Address : " + byteHex_str)

                            #Get Block Size
                            byteHex_str = '0x'+ currentLine[2] + currentLine[3]
                            byteInt = int(byteHex_str, 16) - 3
                            _BlockSize = byteInt
                            print("Block Size : " + str(_BlockSize))


                            #Get StartAddress High Byte
                            byteHex_str = '0x'+ currentLine[4] + currentLine[5]
                            byteInt = int(byteHex_str, 16)
                            _StartAddrHighByte = byteInt

                            #Get StartAddress Low Byte
                            byteHex_str = '0x'+ currentLine[6] + currentLine[7]
                            byteInt = int(byteHex_str, 16)
                            _StartAddrLowByte = byteInt

                            #Get Data bytes to be flashed
                            DataBytes = []
                            printdataBytes = ""
                            for i in xrange(0,(2*_BlockSize),2):
                                byteHex_str = '0x'+ currentLine[8+i] + currentLine[9+i]
                                byteInt = int(byteHex_str, 16)
                                DataBytes.append(byteInt)
                                printdataBytes = printdataBytes + byteHex_str + " "

                            print "Data Bytes to be flashed : " + printdataBytes
                            print "------------------------------------------------------------------------------------"

                            if(_StartAddr >= ERASE_APPLICATION_START_SECTOR):

                                SendWriteFrame(_StartAddrHighByte,_StartAddrLowByte,_BlockSize,DataBytes)

                                for y in range(len(DataBytes)):
                                    tempcrc = CalcCRC_OneData(DataBytes[y],tempcrc)

                            else:
                                print "Out of range Application address encountered : " + hex(_StartAddr)

                    #Write CRC of application code at address 0x1FF0.
                    #This CRC is used by bootloader for cross checking valid application
                    #_LastAddr = _StartAddr + _BlockSize
                    #while((ERASE_APPLICATION_END_SECTOR - _LastAddr + 1) != 0 ):
                    #    tempcrc = CalcCRC_OneData(0xFF,tempcrc)
                    #    _LastAddr += 1

                    #print hex(tempcrc)

                    #tempcrcHighByte = (tempcrc & 0xFF00)>> 8
                    #tempcrcLowByte = (tempcrc & 0x00FF)
                    #SendWriteFrame(0x1F,0xF0,2,[tempcrcHighByte,tempcrcLowByte])

                    #Write to Last Application block so that bootloader writes 0x5AA5 at 0x1FD0
                    #SendWriteFrame(0x1F,0xC0,16,[0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF,0xFF])

                    FlashFile_Obj.close()

                    labelOutputConsole.insert(index, ' ' )
                    index += 1
                    labelOutputConsole.insert(index, 'Flashing Done !!' )
                    index += 1

                    labelOutputConsole.yview(END)

            else:
                print "Handshaking Unsuccessful !!!"


            buttonBrowseFile.config(state='normal')
            buttonFlashFile.config(state='normal')

        else:
            err_MessageBox(5)
    else:
        err_MessageBox(4)






def EstablishConnectionTask(threadName):
    global serialDataRx
    global ACK
    global NACK
    global ackRxCounter
    global establishConnTaskFlag
    global index
    global connectionSuccessful
    global ackRxData
    global APPLICATION_NOT_PRESENT
    global APPLICATION_PRESENT

    while(establishConnTaskFlag == 1):

        print("In EstablishConnectionTask thread")

        if serialHandle.isOpen():
            serialDataRx = serialHandle.read()
            print('Data Rx : ' + (serialDataRx))

            if (serialDataRx != '' and ackRxCounter < 4):

                ackRxData = hex(struct.unpack('<B', serialDataRx)[0])
                print(ackRxData)

                if (ackRxData == hex(ACK)):
                    labelOutputConsole.insert(index, 'Received from Slave : ' + ackRxData)
                    index += 1
                    ackRxCounter += 1
                    if(ackRxCounter == 4):
                        APPLICATION_NOT_PRESENT = 1
                    else:
                        APPLICATION_NOT_PRESENT = 0


                elif (ackRxData == hex(WAKEUP_HEADER)):
                    labelOutputConsole.insert(index, 'Received from Slave : ' + ackRxData)
                    index += 1
                    ackRxCounter += 1
                    if(ackRxCounter == 4):
                        APPLICATION_PRESENT = 1
                    else:
                        APPLICATION_PRESENT = 0


            elif (serialDataRx != '' and ackRxCounter == 4):
                labelOutputConsole.insert(index, 'Connection Successfully Established with Slave Micro-controller !!!')
                index += 1
                ackRxCounter = 0
                establishConnTaskFlag = 0
                connectionSuccessful = 1

                buttonBrowseFile.config(state='normal')
                buttonFlashFile.config(state='normal')
                buttonAbortConn.config(state='normal')
                buttonClearConsole.config(state='normal')

                if(APPLICATION_NOT_PRESENT == 1):
                    buttonIdentify.config(state='normal')
                    buttonRead.config(state='normal')
                    buttonWrite.config(state='normal')
                    buttonEraseSector.config(state='normal')
                    buttonEraseApplication.config(state='normal')
                elif(APPLICATION_PRESENT == 1):
                    buttonIdentify.config(state='disable')
                    buttonRead.config(state='disable')
                    buttonWrite.config(state='disable')
                    buttonEraseSector.config(state='disable')


            elif (ackRxData == hex(NACK)):
                ackRxCounter = 0
                establishConnTaskFlag = 0
                connectionSuccessful = 0
                labelOutputConsole.insert(index, 'Acknowledgment Not received from Slave')
                index += 1

        labelOutputConsole.yview(END)

    #     if establishConnTaskFlag ==1:
    #         root_after_id = root.after(30,EstablishConnectionTask)
    #     else:
    #         labelOutputConsole.yview(END)

    else:
        print("Exiting Thread")

def IdentifyTask(threadName):
    global serialDataRx
    global ACK
    global NACK
    global ackRxCounter
    global identifyTaskFlag
    global index
    global string_bootLoaderVer
    global string_StartAddr
    global string_EndAddr
    global _StartAddrHighByte
    global _StartAddrLowByte
    global _EndAddrHighByte
    global _EndAddrLowByte
    global APPLICATION_NOT_PRESENT
    global APPLICATION_PRESENT
    global handshaking_successful

    handshaking_successful = 0

    while(identifyTaskFlag == 1):

        if serialHandle.isOpen():
            serialDataRx = serialHandle.read()
            print('Data Rx : ' + (serialDataRx))


            if(handshaking_successful == 0):
                if (serialDataRx != '' and ackRxCounter == 0):
                    ackRxData = hex(struct.unpack('<B', serialDataRx)[0])
                    print(ackRxData)

                if (ackRxData == hex(ACK) and ackRxCounter == 0):
                    ackRxCounter += 1
                    serialHandle.write(struct.pack('>B',ACK))
                    time.sleep(0.01)

                elif (ackRxData == hex(ACK) and ackRxCounter == 1):
                    ackRxCounter = 0
                    handshaking_successful = 1

            else:
                if (ackRxCounter == 0):
                    ackRxCounter += 1
                    serialHandle.write(IDENTIFY)
                    time.sleep(0.01)

                    tempcrc = CalcCRC_OneData(0x49,0xFFFF) #Read : 0x49

                    crcHighByte = (tempcrc & 0xFF00)>> 8
                    dataH = struct.pack('>B',crcHighByte)
                    serialHandle.write(dataH)
                    time.sleep(0.01)

                    crcLowByte = (tempcrc & 0x00FF)
                    dataL = struct.pack('>B',crcLowByte)
                    serialHandle.write(dataL)
                    time.sleep(0.01)

                elif (serialDataRx != "" and ackRxCounter == 1):
                    if((hex(struct.unpack('<B', serialDataRx)[0]) != hex(ACK)) and (hex(struct.unpack('<B', serialDataRx)[0]) != hex(NACK))):
                        string_bootLoaderVer = ''
                        string_bootLoaderVer += serialDataRx
                        index += 1
                        ackRxCounter += 1
                elif (serialDataRx != "" and ackRxCounter == 2):
                    string_bootLoaderVer += serialDataRx
                    index += 1
                    ackRxCounter += 1
                elif (serialDataRx != "" and ackRxCounter == 3):
                    string_bootLoaderVer += serialDataRx
                    index += 1
                    ackRxCounter += 1
                elif (serialDataRx != "" and ackRxCounter == 4):
                    string_bootLoaderVer += serialDataRx
                    labelOutputConsole.insert(index, 'Booloader Version : ' + string_bootLoaderVer)
                    index += 1

                    textRxBootVersion.config(state='normal')
                    textRxBootVersion.delete(0, END)
                    textRxBootVersion.insert(0,string_bootLoaderVer)
                    textRxBootVersion.config(state='readonly')

                    ackRxCounter += 1
                elif (serialDataRx != "" and ackRxCounter == 5):
                    _StartAddrHighByte = (struct.unpack('<B', serialDataRx)[0])
                    index += 1
                    ackRxCounter += 1
                elif (serialDataRx != "" and ackRxCounter == 6):
                    _StartAddrLowByte = (struct.unpack('<B', serialDataRx)[0])

                    string_StartAddr = hex(((_StartAddrHighByte & 0x00FF)<< 8) | (_StartAddrLowByte & 0x00FF))

                    labelOutputConsole.insert(index, 'Start Address : ' + (string_StartAddr))
                    index += 1
                    textRxStartAddress.config(state='normal')
                    textRxStartAddress.delete(0, END)
                    textRxStartAddress.insert(0,string_StartAddr)
                    textRxStartAddress.config(state='readonly')
                    ackRxCounter += 1
                elif (serialDataRx != "" and ackRxCounter == 7):
                    _EndAddrHighByte = (struct.unpack('<B', serialDataRx)[0])
                    index += 1
                    ackRxCounter += 1
                elif (serialDataRx != "" and ackRxCounter == 8):
                    _EndAddrLowByte = (struct.unpack('<B', serialDataRx)[0])

                    string_EndAddr = hex(((_EndAddrHighByte & 0x00FF)<< 8) | (_EndAddrLowByte & 0x00FF))

                    labelOutputConsole.insert(index, 'End Address : ' + (string_EndAddr))
                    index += 1
                    textRxEndAddress.config(state='normal')
                    textRxEndAddress.delete(0, END)
                    textRxEndAddress.insert(0,string_EndAddr)
                    textRxEndAddress.config(state='readonly')

                    ackRxCounter += 1

                elif (serialDataRx != "" and ackRxCounter == 9):
                    rxCRCH = str(hex(struct.unpack('<B', serialDataRx)[0]))
                    print('Rx CRC High Byte: ' + rxCRCH)
                    ackRxCounter += 1

                elif (serialDataRx != "" and ackRxCounter == 10):
                    rxCRCL = str(hex(struct.unpack('<B', serialDataRx)[0]))
                    print('Rx CRC Low Byte: ' + rxCRCL)
                    ackRxCounter += 1

                elif (serialDataRx != "" and ackRxCounter == 11):
                    rxAckNack = str(hex(struct.unpack('<B', serialDataRx)[0]))
                    print('Rx Acknowledge Byte: ' + rxAckNack)
                    ackRxCounter += 1
                    identifyTaskFlag = 0
                    handshaking_successful = 0
                    labelOutputConsole.insert(index, 'Identification Completed Successfully!!!')
                    index += 1

                elif (serialDataRx != "" and (hex(struct.unpack('<B', serialDataRx)[0]) == hex(NACK))):
                    ackRxCounter = 0
                    identifyTaskFlag = 0
                    handshaking_successful = 0
                    labelOutputConsole.insert(index, 'Acknowledgment Not received. Identification can\'t be completed Successfully!!!' )
                    index += 1

        labelOutputConsole.yview(END)

    else:
        buttonIdentify.config(state='normal')
        buttonRead.config(state='normal')
        buttonWrite.config(state='normal')
        buttonEraseSector.config(state='normal')
        buttonEraseApplication.config(state='normal')


def ReadTask(threadName):
    global serialDataRx
    global ACK
    global NACK
    global ackRxCounter
    global readTaskFlag
    global index
    global _StartAddrHighByte
    global _StartAddrLowByte
    global _BlockSize
    global string_DataRx
    global readByteFrmSlave
    global readByteCount
    global APPLICATION_NOT_PRESENT
    global APPLICATION_PRESENT
    global handshaking_successful

    handshaking_successful = 0

    while(readTaskFlag == 1):

        if serialHandle.isOpen():
            serialDataRx = serialHandle.read()
            print('Data Rx : ' + (serialDataRx))

            if(handshaking_successful == 0):
                if (serialDataRx != '' and ackRxCounter == 0):
                    ackRxData = hex(struct.unpack('<B', serialDataRx)[0])
                    print(ackRxData)

                if (ackRxData == hex(ACK) and ackRxCounter == 0):
                    ackRxCounter += 1
                    serialHandle.write(struct.pack('>B',ACK))
                    time.sleep(0.01)

                elif (ackRxData == hex(ACK) and ackRxCounter == 1):
                    ackRxCounter = 0
                    handshaking_successful = 1

            else:
                if (ackRxCounter == 0):

                    ackRxCounter += 1

                    serialHandle.write(READ)
                    time.sleep(0.01)

                    tempcrc = CalcCRC_OneData(0x52,0xFFFF) #Read : 0x52

                    try:
                        _StartAddrHighByte = ((int(textBlockStartAddress.get(),16) & 0xFF00) >> 8)
                        tempcrc = CalcCRC_OneData(_StartAddrHighByte,tempcrc)
                        _StartAddrLowByte = (int(textBlockStartAddress.get(),16) & 0x00FF)
                        tempcrc = CalcCRC_OneData(_StartAddrLowByte,tempcrc)
                        print(textBlockSize.get())
                        _BlockSize = int(textBlockSize.get())
                        tempcrc = CalcCRC_OneData(_BlockSize,tempcrc)
                    except:
                        readTaskFlag = 0
                        handshaking_successful = 0
                        err_MessageBox(2)


                    serialHandle.write(struct.pack('>B',_StartAddrHighByte))
                    time.sleep(0.01)
                    serialHandle.write(struct.pack('>B',_StartAddrLowByte))
                    time.sleep(0.01)
                    serialHandle.write(struct.pack('>B',_BlockSize))
                    time.sleep(0.01)

                    crcHighByte = (tempcrc & 0xFF00)>> 8
                    serialHandle.write(struct.pack('>B',crcHighByte))
                    time.sleep(0.01)

                    crcLowByte = (tempcrc & 0x00FF)
                    serialHandle.write(struct.pack('>B',crcLowByte))
                    time.sleep(0.01)

                    string_DataRx = ''

                elif (serialDataRx != '' and ackRxCounter == 1 and _BlockSize>0):

                    if(hex(struct.unpack('<B', serialDataRx)[0]) == hex(NACK)):
                        readTaskFlag = 0
                        handshaking_successful = 0
                        ackRxCounter = 0
                        labelOutputConsole.insert(index, 'Acknowledgment Not received. Data Receive Unsuccessful !!!' )
                        index += 1

                    else:
                        tempData = str(hex(struct.unpack('<B', serialDataRx)[0]))

                        if (readByteCount == 16):
                            labelOutputConsole.insert(index,readByteFrmSlave)
                            index += 1
                            readByteCount = 0
                            readByteFrmSlave = '\n' + '    '
                        elif (readByteCount%4 == 0):
                            readByteFrmSlave = readByteFrmSlave + '    '

                        readByteFrmSlave  = readByteFrmSlave + tempData[:4] + ' '
                        readByteCount += 1

                        if _BlockSize==1:
                            ackRxCounter += 1

                        _BlockSize -= 1

                elif (ackRxCounter == 2 and _BlockSize == 0):
                    #rxCRCH = str(hex(struct.unpack('<B', serialDataRx)[0]))
                    #readByteFrmSlave = readByteFrmSlave + ' ' + rxCRCH
                    ackRxCounter += 1

                elif (ackRxCounter == 3 and _BlockSize == 0):
                    #rxCRCL = str(hex(struct.unpack('<B', serialDataRx)[0]))
                    #readByteFrmSlave = readByteFrmSlave + ' ' + rxCRCL
                    ackRxCounter += 1

                elif (ackRxCounter == 4 and _BlockSize == 0):
                    rxAckNack = str(hex(struct.unpack('<B', serialDataRx)[0]))
                    #readByteFrmSlave = readByteFrmSlave + ' ' + rxAckNack

                    readTaskFlag = 0
                    handshaking_successful = 0
                    ackRxCounter = 0

                    labelOutputConsole.insert(index, readByteFrmSlave)
                    index += 1

                    if rxAckNack == hex(ACK):
                        labelOutputConsole.insert(index, 'Acknowledgment received. Data Receive Successful !!!')
                        index += 1
                    elif rxAckNack == hex(NACK):
                        labelOutputConsole.insert(index, 'Acknowledgment Not received. Data Receive Unsuccessful !!!' )
                        index += 1

        labelOutputConsole.yview(END)

    else:
        buttonIdentify.config(state='normal')
        buttonRead.config(state='normal')
        buttonWrite.config(state='normal')
        buttonEraseSector.config(state='normal')
        buttonEraseApplication.config(state='normal')

def WriteTask(threadName):
    global serialDataRx
    global ACK
    global NACK
    global ackRxCounter
    global writeTaskFlag
    global index
    global _StartAddrHighByte
    global _StartAddrLowByte
    global _BlockSize
    global string_DataRx
    global writeDataRandoms_hex
    global WriteBytesIndex
    global TotalStartAddr
    global APPLICATION_NOT_PRESENT
    global APPLICATION_PRESENT
    global handshaking_successful

    handshaking_successful = 0

    while(writeTaskFlag == 1):

        if serialHandle.isOpen():
            serialDataRx = serialHandle.read()
            print('Data Rx : ' + (serialDataRx))

            if(handshaking_successful == 0):
                if (serialDataRx != '' and ackRxCounter == 0):
                    ackRxData = hex(struct.unpack('<B', serialDataRx)[0])
                    print(ackRxData)

                if (ackRxData == hex(ACK) and ackRxCounter == 0):
                    ackRxCounter += 1
                    serialHandle.write(struct.pack('>B',ACK))
                    time.sleep(0.01)

                elif (ackRxData == hex(ACK) and ackRxCounter == 1):
                    ackRxCounter = 0
                    handshaking_successful = 1

            else:
                if (ackRxCounter == 0):
                    ackRxCounter += 1

                    try:
                        _StartAddrHighByte = ((int(textBlockStartAddress.get(),16) & 0xFF00) >> 8)
                        _StartAddrLowByte = (int(textBlockStartAddress.get(),16) & 0x00FF)
                        _BlockSize = int(textBlockSize.get())
                    except:
                        writeTaskFlag = 0
                        handshaking_successful = 0
                        err_MessageBox(2)

                    print(writeDataRandoms_hex)


                elif (ackRxCounter == 1 and (((WriteBytesIndex == 0) or (serialDataRx != '')))):
                    if ((WriteBytesIndex == 0) or (hex(struct.unpack('<B', serialDataRx)[0]) == hex(ACK))):
                        countBytes = 0
                        tmpRandomVal = [0 for x in range(64)]
                        x = WriteBytesIndex
                        for x in xrange(WriteBytesIndex,len(writeDataRandoms_hex)):
                            if countBytes == 64:
                                countBytes = 0
                                print('-------------------')
                                print(str(hex(TotalStartAddr)))
                                print('-------------------')
                                SendWriteFrame(_StartAddrHighByte,_StartAddrLowByte,64,tmpRandomVal)
                                TotalStartAddr = TotalStartAddr + 64
                                _StartAddrHighByte = ((TotalStartAddr & 0xFF00) >> 8)
                                _StartAddrLowByte = (TotalStartAddr & 0x00FF)
                                _BlockSize = _BlockSize - 64
                                break
                            else:
                                tmpRandomVal[countBytes] = int(writeDataRandoms_hex[x],16)
                                print(tmpRandomVal[countBytes])
                                countBytes += 1

                        WriteBytesIndex = x

                        if WriteBytesIndex == (len(writeDataRandoms_hex) - 1):
                            SendWriteFrame(_StartAddrHighByte,_StartAddrLowByte,_BlockSize,tmpRandomVal)
                            ackRxCounter += 1

                    elif (hex(struct.unpack('<B', serialDataRx)[0]) == hex(NACK)):
                        ackRxCounter = 0
                        writeTaskFlag = 0
                        handshaking_successful = 0
                        labelOutputConsole.insert(index, 'Acknowledgment Not received. Write Operation failed !!!')
                        index += 1

                elif (ackRxCounter == 2 and (serialDataRx != '')):
                    ackRxCounter += 1
                    dataStr = ''
                    byteCount = 0
                    labelOutputConsole.insert(index, 'Data sent : ')
                    index += 1
                    for x in range(len(writeDataRandoms_hex)):
                        if (byteCount == 16):
                            labelOutputConsole.insert(index,dataStr)
                            index += 1
                            byteCount = 0
                            dataStr = '\n' + '    '
                        elif (byteCount%4 == 0):
                            dataStr = dataStr + '    '

                        dataStr  = dataStr + writeDataRandoms_hex[x] + ' '
                        byteCount += 1

                    labelOutputConsole.insert(index,dataStr)
                    index += 1

                    if (hex(struct.unpack('<B', serialDataRx)[0]) == hex(NACK)):
                        ackRxCounter = 0
                        writeTaskFlag = 0
                        handshaking_successful = 0
                        labelOutputConsole.insert(index, 'Acknowledgment Not received. Write Operation failed !!!')
                        index += 1
                    elif (hex(struct.unpack('<B', serialDataRx)[0]) == hex(ACK)):
                        ackRxCounter = 0
                        writeTaskFlag = 0
                        handshaking_successful = 0
                        labelOutputConsole.insert(index, 'Acknowledgment received. Write Operation finished successfully !!!')
                        index += 1

                elif ((ackRxCounter == 3) and (serialDataRx != '')):
                    if (hex(struct.unpack('<B', serialDataRx)[0]) == hex(NACK)):
                        ackRxCounter = 0
                        writeTaskFlag = 0
                        handshaking_successful = 0
                        labelOutputConsole.insert(index, 'Acknowledgment Not received. Write Operation failed !!!')
                        index += 1
                    elif (hex(struct.unpack('<B', serialDataRx)[0]) == hex(ACK)):
                        ackRxCounter = 0
                        writeTaskFlag = 0
                        handshaking_successful = 0
                        labelOutputConsole.insert(index, 'Acknowledgment received. Write Operation finished successfully !!!')
                        index += 1


        labelOutputConsole.yview(END)

    else:
        buttonIdentify.config(state='normal')
        buttonRead.config(state='normal')
        buttonWrite.config(state='normal')
        buttonEraseSector.config(state='normal')
        buttonEraseApplication.config(state='normal')


def EraseTask(threadName):
    global serialDataRx
    global ACK
    global NACK
    global ackRxCounter
    global eraseSectorTaskFlag
    global index
    global _StartAddrHighByte
    global _StartAddrLowByte
    global string_DataRx
    global APPLICATION_NOT_PRESENT
    global APPLICATION_PRESENT
    global handshaking_successful

    handshaking_successful = 0


    while(eraseSectorTaskFlag == 1):

        if serialHandle.isOpen():
            serialDataRx = serialHandle.read()
            print('Data Rx : ' + (serialDataRx))

            if(handshaking_successful == 0):
                if (serialDataRx != '' and ackRxCounter == 0):
                    ackRxData = hex(struct.unpack('<B', serialDataRx)[0])
                    print(ackRxData)

                if (ackRxData == hex(ACK) and ackRxCounter == 0):
                    ackRxCounter += 1
                    serialHandle.write(struct.pack('>B',ACK))
                    time.sleep(0.01)

                elif (ackRxData == hex(ACK) and ackRxCounter == 1):
                    ackRxCounter = 0
                    handshaking_successful = 1

            else:
                if (ackRxCounter == 0):
                    ackRxCounter += 1

                    serialHandle.write(ERASE)
                    time.sleep(0.01)

                    tempcrc = CalcCRC_OneData(0x45,0xFFFF) #ERASE : 0x45

                    try:
                        _StartAddrHighByte = ((int(textEraseBlockStartAddress.get(),16) & 0xFF00) >> 8)
                        tempcrc = CalcCRC_OneData(_StartAddrHighByte,tempcrc)
                        _StartAddrLowByte = (int(textEraseBlockStartAddress.get(),16) & 0x00FF)
                        tempcrc = CalcCRC_OneData(_StartAddrLowByte,tempcrc)

                    except:
                        eraseSectorTaskFlag = 0
                        handshaking_successful = 0
                        err_MessageBox(2)


                    serialHandle.write(struct.pack('>B',_StartAddrHighByte))
                    time.sleep(0.01)
                    serialHandle.write(struct.pack('>B',_StartAddrLowByte))
                    time.sleep(0.01)


                    crcHighByte = (tempcrc & 0xFF00)>> 8
                    serialHandle.write(struct.pack('>B',crcHighByte))
                    time.sleep(0.01)

                    crcLowByte = (tempcrc & 0x00FF)
                    serialHandle.write(struct.pack('>B',crcLowByte))
                    time.sleep(0.01)

                    string_DataRx = ''

                elif (serialDataRx != "" and ackRxCounter == 1):
                    if(hex(struct.unpack('<B', serialDataRx)[0]) == hex(ACK)):
                        labelOutputConsole.insert(index, 'Acknowledgment received, Block erased successfully !!!')
                        index += 1
                        ackRxCounter = 0
                        eraseSectorTaskFlag = 0
                        handshaking_successful = 0
                    elif(hex(struct.unpack('<B', serialDataRx)[0]) == hex(NACK)):
                        labelOutputConsole.insert(index, 'Acknowledgment Not received, Block erase failed !!!')
                        index += 1
                        ackRxCounter = 0
                        eraseSectorTaskFlag = 0
                        handshaking_successful = 0

        labelOutputConsole.yview(END)

    else:
        buttonIdentify.config(state='normal')
        buttonRead.config(state='normal')
        buttonWrite.config(state='normal')
        buttonEraseSector.config(state='normal')
        buttonEraseApplication.config(state='normal')


def FlashEraseApplicationTask():
    global serialDataRx
    global ACK
    global NACK
    global ackRxCounter
    global eraseApplicationTaskFlag
    global index
    global _StartAddrHighByte
    global _StartAddrLowByte
    global ERASE_APPLICATION_START_SECTOR
    global EraseApplicationSectorIndex
    global TotalStartAddr

    EraseApplicationSectorIndex = 0
    TotalStartAddr = ERASE_APPLICATION_START_SECTOR

    while(eraseApplicationTaskFlag == 1):

        if serialHandle.isOpen():
            serialDataRx = serialHandle.read()
            print('Data Rx : ' + (serialDataRx))

            if((EraseApplicationSectorIndex == 0)):

                _StartAddrHighByte = (( TotalStartAddr & 0xFF00) >> 8)
                _StartAddrLowByte = (TotalStartAddr & 0x00FF)
                SendEraseFrame(_StartAddrHighByte,_StartAddrLowByte)
                EraseApplicationSectorIndex += 1

            elif ((hex(struct.unpack('<B', serialDataRx)[0]) == hex(ACK))):
                labelOutputConsole.insert(index, str(hex(TotalStartAddr)) + ' : Acknowledgment received, Sector erased successfully !!!')
                index += 1
                EraseApplicationSectorIndex += 1
                TotalStartAddr = TotalStartAddr + 512

                if(TotalStartAddr < int(0x2000)):
                    _StartAddrHighByte = (( TotalStartAddr & 0xFF00) >> 8)
                    _StartAddrLowByte = (TotalStartAddr & 0x00FF)

                    SendEraseFrame(_StartAddrHighByte,_StartAddrLowByte)
                else:
                    ackRxCounter = 0
                    eraseApplicationTaskFlag = 0


            elif(hex(struct.unpack('<B', serialDataRx)[0]) == hex(NACK)):
                labelOutputConsole.insert(index, str(hex(TotalStartAddr)) + ' : Acknowledgment Not received, Sector erase failed !!!')
                index += 1
                ackRxCounter = 0
                EraseApplicationSectorIndex = 0
                TotalStartAddr = ERASE_APPLICATION_START_SECTOR
                eraseApplicationTaskFlag = 1
                break;

        labelOutputConsole.yview(END)






def EraseApplicationTask(threadName):
    global serialDataRx
    global ACK
    global NACK
    global ackRxCounter
    global eraseApplicationTaskFlag
    global index
    global _StartAddrHighByte
    global _StartAddrLowByte
    global ERASE_APPLICATION_START_SECTOR
    global EraseApplicationSectorIndex
    global TotalStartAddr
    global APPLICATION_NOT_PRESENT
    global APPLICATION_PRESENT
    global handshaking_successful

    handshaking_successful = 0

    while(eraseApplicationTaskFlag == 1):

        if serialHandle.isOpen():
            serialDataRx = serialHandle.read()
            print('Data Rx : ' + (serialDataRx))

            if(handshaking_successful == 0):
                if (serialDataRx != '' and ackRxCounter == 0):
                    ackRxData = hex(struct.unpack('<B', serialDataRx)[0])
                    print(ackRxData)

                if (ackRxData == hex(ACK) and ackRxCounter == 0):
                    ackRxCounter += 1
                    serialHandle.write(struct.pack('>B',ACK))
                    time.sleep(0.01)

                elif (ackRxData == hex(ACK) and ackRxCounter == 1):
                    ackRxCounter = 0
                    handshaking_successful = 1

            else:
                if ((serialDataRx == "") and (ackRxCounter == 0)):
                    ackRxCounter += 1

                    _StartAddrHighByte = (( TotalStartAddr & 0xFF00) >> 8)
                    _StartAddrLowByte = (TotalStartAddr & 0x00FF)

                    EraseApplicationSectorIndex = 0

                elif (((EraseApplicationSectorIndex == 0) or (serialDataRx != "")) and ackRxCounter == 1):

                    if((EraseApplicationSectorIndex == 0)):

                        SendEraseFrame(_StartAddrHighByte,_StartAddrLowByte)
                        EraseApplicationSectorIndex += 1

                    elif ((hex(struct.unpack('<B', serialDataRx)[0]) == hex(ACK))):
                        labelOutputConsole.insert(index, str(hex(TotalStartAddr)) + ' : Acknowledgment received, Sector erased successfully !!!')
                        index += 1
                        EraseApplicationSectorIndex += 1
                        TotalStartAddr = TotalStartAddr + 512

                        if(TotalStartAddr < int(0x2000)):
                            _StartAddrHighByte = (( TotalStartAddr & 0xFF00) >> 8)
                            _StartAddrLowByte = (TotalStartAddr & 0x00FF)

                            SendEraseFrame(_StartAddrHighByte,_StartAddrLowByte)
                        else:
                            ackRxCounter = 0
                            eraseApplicationTaskFlag = 0
                            handshaking_successful = 0

                    elif(hex(struct.unpack('<B', serialDataRx)[0]) == hex(NACK)):
                        labelOutputConsole.insert(index, str(hex(TotalStartAddr)) + ' : Acknowledgment Not received, Sector erase failed !!!')
                        index += 1
                        ackRxCounter = 0
                        eraseApplicationTaskFlag = 0
                        handshaking_successful = 0

        labelOutputConsole.yview(END)

    else:
        buttonIdentify.config(state='normal')
        buttonRead.config(state='normal')
        buttonWrite.config(state='normal')
        buttonEraseSector.config(state='normal')
        buttonEraseApplication.config(state='normal')




def SendEraseFrame(_StartAddrHighByte,_StartAddrLowByte):

    if serialHandle.isOpen():

        serialHandle.write(ERASE)
        time.sleep(0.01)

        tempcrc = CalcCRC_OneData(0x45,0xFFFF) #Erase : 0x45
        tempcrc = CalcCRC_OneData(_StartAddrHighByte,tempcrc)
        tempcrc = CalcCRC_OneData(_StartAddrLowByte,tempcrc)

        serialHandle.write(struct.pack('>B',_StartAddrHighByte))
        time.sleep(0.01)
        serialHandle.write(struct.pack('>B',_StartAddrLowByte))
        time.sleep(0.01)

        crcHighByte = (tempcrc & 0xFF00)>> 8
        serialHandle.write(struct.pack('>B',crcHighByte))
        time.sleep(0.01)

        crcLowByte = (tempcrc & 0x00FF)
        serialHandle.write(struct.pack('>B',crcLowByte))
        time.sleep(0.01)




def SendWriteFrame(_StartAddrHighByte,_StartAddrLowByte,_BlockSize,DataBytes):

    if serialHandle.isOpen():

        serialHandle.write(WRITE)
        time.sleep(0.01)

        tempcrc = CalcCRC_OneData(0x57,0xFFFF) #Write : 0x57
        tempcrc = CalcCRC_OneData(_StartAddrHighByte,tempcrc)
        tempcrc = CalcCRC_OneData(_StartAddrLowByte,tempcrc)
        tempcrc = CalcCRC_OneData(_BlockSize,tempcrc)

        serialHandle.write(struct.pack('>B',_StartAddrHighByte))
        time.sleep(0.01)
        serialHandle.write(struct.pack('>B',_StartAddrLowByte))
        time.sleep(0.01)
        serialHandle.write(struct.pack('>B',_BlockSize))
        time.sleep(0.01)

        for i in range(0,_BlockSize):
            tempcrc = CalcCRC_OneData(DataBytes[i], tempcrc)
            serialHandle.write(struct.pack('>B',DataBytes[i]))
            time.sleep(0.01)

        crcHighByte = (tempcrc & 0xFF00)>> 8
        serialHandle.write(struct.pack('>B',crcHighByte))
        time.sleep(0.01)

        crcLowByte = (tempcrc & 0x00FF)
        serialHandle.write(struct.pack('>B',crcLowByte))
        time.sleep(0.01)

        print("-----------------Write Frame-----------------------------")
        print(str(0x57),str(_StartAddrHighByte),str(_StartAddrLowByte),str(_BlockSize),str(crcHighByte),str(crcLowByte))
        print("---------------------------------------------------------")

root.mainloop()
