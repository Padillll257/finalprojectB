import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Point
from std_msgs.msg import Int32
import serial
import time

class ArduinoBridge(Node):
    def __init__(self):
        super().__init__('bridge')
        
        try:
            self.ser = serial.Serial('/dev/ttyACM0', 115200, timeout=0.1)
            self.ser.flushInput() 
            self.get_logger().info("Koneksi Serial Berhasil!")
        except Exception as e:
            self.get_logger().error(f"Gagal koneksi serial: {e}")
            exit()

        # Publisher vision_state
        self.state_publisher = self.create_publisher(Int32, '/vision_state', 10)
        
        # Subscriber object_position
        self.subscription = self.create_subscription(
            Point,
            '/object_position',
            self.position_callback,
            10)
        
        self.target_point = None

        self.create_timer(0.01, self.serial_listener)

    def position_callback(self, msg):
        self.target_point = msg
        self.get_logger().info(f"Koordinat ROS diterima: x={msg.x:.2f}, y={msg.y:.2f}")

    def serial_listener(self):
        if self.ser.in_waiting > 0:
            try:
                raw_line = self.ser.readline()
                line = raw_line.decode('utf-8', errors='ignore').strip()
                
                if not line:
                    return

                if "STATE:" in line:
                    try:
                        state_val = int(line.split(":")[1])
                        
                        # Publish state ke ROS
                        msg_state = Int32()
                        msg_state.data = state_val
                        self.state_publisher.publish(msg_state)
                        self.get_logger().info(f"Arduino mengirim State: {state_val}")
                        if state_val in [1, 2]:
                            if self.target_point is not None:
                                # Kirim data ke Arduino via serial format "x,y\n"
                                payload = f"{self.target_point.x},{self.target_point.y}\n"
                                self.ser.write(payload.encode())
                                self.get_logger().info(f"Mengirim ke Arduino: {payload}")
                                # Reset target agar menunggu koordinat baru untuk state selanjutnya
                                self.target_point = None
                            else:
                                self.get_logger().warn("Arduino minta data, tapi belum ada koordinat di topic /object_position!")
                    
                    except (IndexError, ValueError):
                        self.get_logger().error(f"Format STATE salah: {line}")
                        
            except Exception as e:
                self.get_logger().warn(f"Error pada serial listener: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = ArduinoBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()