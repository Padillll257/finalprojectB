import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Point
from std_msgs.msg import Int32   
import cv2 as cv
import numpy as np
from ultralytics import YOLO
import time                    
import math                    


class VisionPublisher(Node):

    def __init__(self):
        super().__init__('detect')
        self.publisher_ = self.create_publisher(Point,'object_position',10)
        self.state = 0
        self.state_sub = self.create_subscription(
            Int32,
            'vision_state',
            self.state_callback,
            10
        )
        self.last_position = None
        self.stable_start_time = None
        self.position_tolerance = 0.5  # cm
        self.stable_duration = 0.5     # seconds

        fs = cv.FileStorage("/home/dzaki/workros/finale/src/dataset/calibration.yaml",cv.FILE_STORAGE_READ)

        camera_matrix = fs.getNode("camera_matrix").mat()
        dist_coeffs = fs.getNode("distortion_coefficients").mat()
        fs.release()

        self.image_width = 1280
        self.image_height = 720

        new_camera_matrix, self.roi = cv.getOptimalNewCameraMatrix(camera_matrix,dist_coeffs,(self.image_width, self.image_height),1,(self.image_width, self.image_height))

        self.mapx, self.mapy = cv.initUndistortRectifyMap(camera_matrix,dist_coeffs,None,new_camera_matrix,(self.image_width, self.image_height),cv.CV_32FC1)

        self.frame_pixels = np.float32([
            [410, 40],
            [920, 40],
            [920, 640],
            [410, 640]
        ])

        real_width = 46.0
        real_height = 54.0

        self.H = cv.getPerspectiveTransform(self.frame_pixels,np.float32([[0, real_height],[real_width, real_height],[real_width, 0],[0, 0]]))

        self.yolo_model = YOLO("/home/dzaki/workros/finale/src/dataset/payload.pt")

        self.aruco_dict = cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_100)

        self.aruco_params = cv.aruco.DetectorParameters()

        self.cap = cv.VideoCapture(2)
        self.cap.set(cv.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv.CAP_PROP_FRAME_HEIGHT, 720)

        self.timer = self.create_timer(0.033, self.process_frame)
    def state_callback(self, msg):
        self.state = msg.data
        self.last_position = None
        self.stable_start_time = None
        self.get_logger().info(f"State diubah ke{self.state}")
    def is_stable(self, x, y):

        now = time.time()

        if self.last_position is None:
            self.last_position = (x, y)
            self.stable_start_time = now
            return False

        dist = math.sqrt(
            (x - self.last_position[0])**2 +
            (y - self.last_position[1])**2
        )

        if dist > self.position_tolerance:
            self.last_position = (x, y)
            self.stable_start_time = now
            return False

        if now - self.stable_start_time >= self.stable_duration:
            return True

        return False

    def undistort_frame(self, frame):
        undistorted = cv.remap(frame, self.mapx, self.mapy, cv.INTER_LINEAR)
        x, y, w, h = self.roi
        return undistorted[y:y+h, x:x+w]

    def pixel_to_real(self, point):
        pts = np.array([[point]], dtype=np.float32)
        real_pt = cv.perspectiveTransform(pts, self.H)
        return float(real_pt[0][0][0]), float(real_pt[0][0][1])

    def process_frame(self):

        ret, frame = self.cap.read()
        if not ret:
            return

        frame = self.undistort_frame(frame)
        output = frame.copy()

        for pt in self.frame_pixels:
            cv.circle(output, tuple(pt.astype(int)), 6, (0, 0, 255), -1)

        cv.polylines(output,[self.frame_pixels.astype(int)],True,(0, 255, 0),2)
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)

        if self.state == 1:

            corners, ids, _ = cv.aruco.detectMarkers(gray,self.aruco_dict,parameters=self.aruco_params)

            if ids is not None:
                for marker in corners:

                    pts = marker[0]
                    center = np.mean(pts, axis=0)
                    real_x, real_y = self.pixel_to_real(center)
                    dx = pts[1][0] - pts[0][0]
                    dy = pts[1][1] - pts[0][1]
                    angle = float(np.arctan2(dy, dx))
                    if self.is_stable(real_x, real_y):

                        msg = Point()
                        msg.x = real_x
                        msg.y = real_y
                        msg.z = angle
                        self.publisher_.publish(msg)
                    cv.circle(output, tuple(center.astype(int)), 6, (255, 0, 0), -1)

                    text = f"A: ({real_x:.1f}, {real_y:.1f}, {angle:.2f})"
                    cv.putText(output, text,(int(center[0]), int(center[1]-10)),cv.FONT_HERSHEY_SIMPLEX,0.6, (255, 100, 0), 2)
        if self.state == 2:

            results = self.yolo_model(frame, verbose=False)

            for r in results:
                for box in r.boxes:

                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    real_x, real_y = self.pixel_to_real((center_x, center_y))
                    if self.is_stable(real_x, real_y):

                        msg = Point()
                        msg.x = real_x
                        msg.y = real_y
                        msg.z = 0.0
                        self.publisher_.publish(msg)
                    cv.rectangle(output,(int(x1), int(y1)),(int(x2), int(y2)),(0, 255, 255), 2)

                    cv.circle(output,(int(center_x), int(center_y)),6,(0, 255, 255), -1)

                    text = f"B: ({real_x:.1f}, {real_y:.1f})"
                    cv.putText(output, text,(int(center_x), int(center_y)-10),cv.FONT_HERSHEY_SIMPLEX,0.5, (0, 255, 255), 2)

        cv.imshow("camera", output)
        cv.waitKey(1)


def main():
    rclpy.init()
    node = VisionPublisher()
    rclpy.spin(node)

    node.cap.release()
    cv.destroyAllWindows()
    rclpy.shutdown()


if __name__ == '__main__':
    main()