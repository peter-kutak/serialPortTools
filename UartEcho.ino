
#include <HardwareSerial.h>
HardwareSerial uart(2);

void setup() {
  uart.setPins(3,1,35,13);
  uart.begin(115200,SERIAL_8N1);
  uart.setHwFlowCtrlMode(UART_HW_FLOWCTRL_CTS_RTS);
  //uart.setHwFlowCtrlMode(UART_HW_FLOWCTRL_DISABLE);
}

void loop() {
  if (uart.available()) {      
    uart.write(uart.read());   
  }
  usleep(100);//flow control sa data po case zacnu stracat
}
