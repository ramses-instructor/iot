from machine import Pin
from machine import Timer
from time import sleep_ms
import bluetooth
import ustruct
import random

_ADV_TYPE_FLAGS = const(0x01)
_ADV_TYPE_NAME = const(0x09)


global ble_msg
global is_ble_connected

class ESP32_BLE():
    def __init__(self, name):
        global adv_payload
        # Create internal objects for the onboard LED
        # blinking when no BLE device is connected
        # stable ON when connected
        self.led = Pin(2, Pin.OUT)
        self.timer1 = Timer(0)
        
        self.name = name
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.config(gap_name = name)
        self.adv_payload = self.create_adv_payload( name )
        print( f'Starting BLE device as {self.ble.config("gap_name")}')
        
        self.disconnected()
        self.ble.irq(self.ble_irq)
        self.register()
        self.advertiser()
        global ble_msg
        ble_msg = None
        
    def create_adv_payload(self, name):
        payload = bytearray()
        # Add flags for general discoverability
        payload += ustruct.pack('<BB', 2, _ADV_TYPE_FLAGS) + b'\x06'
        # Add the device name
        payload += ustruct.pack('<BB', len(name) + 1, _ADV_TYPE_NAME) + name.encode('utf-8')
        return payload

        
    def is_connected(self):
        return is_ble_connected
 
    def connected(self):
        global is_ble_connected
        is_ble_connected = True
        self.led.value(1)
        self.timer1.deinit()
 
    def disconnected(self):
        global is_ble_connected
        is_ble_connected = False
        self.timer1.init(period=1000, mode=Timer.PERIODIC, callback=lambda t: self.led.value(not self.led.value()))
 
    def ble_irq(self, event, data):
        global ble_msg
        
#        print( f'event= {event}' )
        
        if event == 1: #_IRQ_CENTRAL_CONNECT:
                       # A central has connected to this peripheral
            self.connected()
 
        elif event == 2: #_IRQ_CENTRAL_DISCONNECT:
                         # A central has disconnected from this peripheral.
            self.advertiser()
            self.disconnected()
        
        elif event == 3: #_IRQ_GATTS_WRITE:
                         # A client has written to this characteristic or descriptor.          
            buffer = self.ble.gatts_read(self.rx)
            ble_msg = buffer.decode('UTF-8').strip()

    def get_message( self ):
        global ble_msg
        if ( not ble_msg is None ) :
            message = ble_msg
            ble_msg = None
            return message
        else:
            return None

    def register(self):        
        # Nordic UART Service (NUS)
        
        SUFFIX = ''.join( random.choice('0123456789ABCDEF') for _ in range( 0 , 12 ) )
        NUS_UUID = '6E400001-B5A3-F393-E0A9-' + SUFFIX
        RX_UUID = '6E400002-B5A3-F393-E0A9-' + SUFFIX
        TX_UUID = '6E400003-B5A3-F393-E0A9-' + SUFFIX
        print ( f'NUS UUID {NUS_UUID}' )
        # E50E24DCCA9E
            
        BLE_NUS = bluetooth.UUID(NUS_UUID)
        BLE_RX = (bluetooth.UUID(RX_UUID), bluetooth.FLAG_WRITE)
        BLE_TX = (bluetooth.UUID(TX_UUID), bluetooth.FLAG_NOTIFY)
            
        BLE_UART = (BLE_NUS, (BLE_TX, BLE_RX,))
        SERVICES = (BLE_UART, )
        ((self.tx, self.rx,), ) = self.ble.gatts_register_services(SERVICES)
 
    def send(self, data):
        self.ble.gatts_notify(0, self.tx, data )
 
    def advertiser(self):
        name = bytes(self.name, 'UTF-8')
        adv_data = bytearray(b'\x02\x01\x02') + bytearray((len(name) + 1, 0x09)) + name
        self.ble.gap_advertise(100, self.adv_payload)
        print(f"ble {name} device ready")
                # adv_data
                # raw: 0x02010209094553503332424C45
                # b'x02x01x02ttESP32BLE'
                #
                # 0x02 - General discoverable mode
                # 0x01 - AD Type = 0x01
                # 0x02 - value = 0x02
                
                # https://jimmywongiot.com/2019/08/13/advertising-payload-format-on-ble/
                # https://docs.silabs.com/bluetooth/latest/general/adv-and-scanning/bluetooth-adv-data-basics