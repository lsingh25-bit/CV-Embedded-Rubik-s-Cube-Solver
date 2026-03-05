import cv2
import numpy as np
import kociemba
import serial
import time
import sys  


CAMERA_INDEX = 0      
ARDUINO_PORT = '/dev/tty.usbserial-1140'  
BOX_SIZE = 100        

GAP = 10              


try:
    arduino = serial.Serial(ARDUINO_PORT, 9600, timeout=2)
    time.sleep(2) 
    print(f" Connected to {ARDUINO_PORT}")
except:
    print(" Simulation Mode.")
    arduino = None

def send_command(cmd):
    if arduino:
        arduino.write(cmd.encode())
    
    
    if cmd.upper() == 'U': 
        time.sleep(4.0) 
    else: 
        time.sleep(0.5)

def execute_solution(solution_str):
    moves = solution_str.split()
    
    print(f"\n EXECUTING: {solution_str}")
    

    for move in moves:
        base_move = move[0]
        
        
        if "'" in move: 
            send_command(base_move.lower())
            
        
        elif "2" in move:
            send_command(base_move)
            time.sleep(0.1)
            send_command(base_move)
            
        
        else:
            send_command(base_move)
            
    print("\n DONE. Cube Solved.")


color_defs = [
    (([0, 0, 150], [180, 80, 255]), 'W'),
    (([0, 100, 100], [3, 255, 255]), 'R'),
    (([170, 100, 100], [180, 255, 255]), 'R'),
    (([4, 70, 70], [20, 255, 255]), 'O'),
    (([21, 60, 60], [35, 255, 255]), 'Y'),
    (([36, 60, 60], [85, 255, 255]), 'G'),
    (([86, 80, 80], [130, 255, 255]), 'B')
]

def get_color_code(hsv_val):
    h, s, v = hsv_val
    for (lower, upper), code in color_defs:
        l = np.array(lower, dtype="uint8")
        u = np.array(upper, dtype="uint8")
        if (h>=l[0] and h<=u[0]) and (s>=l[1] and s<=u[1]) and (v>=l[2] and v<=u[2]):
            return code
    return '?'

def scan_cube():
    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    faces = [
        {'name': 'UP (White)',   'code': 'U', 'center': 'W', 'guide': 'Top Border: BLUE'},
        {'name': 'RIGHT (Red)',  'code': 'R', 'center': 'R', 'guide': 'Top Border: WHITE'},
        {'name': 'FRONT (Green)','code': 'F', 'center': 'G', 'guide': 'Top Border: WHITE'},
        {'name': 'DOWN (Yellow)','code': 'D', 'center': 'Y', 'guide': 'Top Border: GREEN '},
        {'name': 'LEFT (Orange)','code': 'L', 'center': 'O', 'guide': 'Top Border: WHITE'},
        {'name': 'BACK (Blue)',  'code': 'B', 'center': 'B', 'guide': 'Top Border: WHITE'}
    ]
    
    captured_data = {}
    

    for face in faces:
        while True:
            ret, frame = cap.read()
            if not ret: break
            frame = cv2.flip(frame, 1) # Flip ON
            h, w, _ = frame.shape
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            grid_w = (3 * BOX_SIZE) + (2 * GAP)
            grid_h = (3 * BOX_SIZE) + (2 * GAP)
            start_x = (w - grid_w) // 2
            start_y = (h - grid_h) // 2
            
            detected_face_colors = []
            
            
            for i in range(3): 
                for j in range(2, -1, -1): 
                    x = start_x + j * (BOX_SIZE + GAP)
                    y = start_y + i * (BOX_SIZE + GAP)
                    
                    cv2.rectangle(frame, (x, y), (x + BOX_SIZE, y + BOX_SIZE), (0, 255, 0), 2)
                    roi_hsv = hsv[y+20:y+BOX_SIZE-20, x+20:x+BOX_SIZE-20]
                    if roi_hsv.size > 0:
                        avg = np.mean(roi_hsv, axis=(0,1))
                        color_code = get_color_code(avg)
                    else:
                        color_code = '?'
                    
                    if i == 1 and j == 1:
                        cv2.rectangle(frame, (x, y), (x + BOX_SIZE, y + BOX_SIZE), (0, 0, 255), 3)
                        cv2.putText(frame, face['center'], (x+30, y+BOX_SIZE//2+10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,255), 2)
                    else:
                        detected_face_colors.append(color_code)
                        cv2.putText(frame, color_code, (x+30, y+BOX_SIZE//2+10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

            cv2.putText(frame, f"SCAN: {face['name']}", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)
            cv2.putText(frame, f" {face['guide']}", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.putText(frame, "[SPACE] Capture | [Q] Quit", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)

            cv2.imshow("Scanner", frame)
            
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == 32: 
                full_face = detected_face_colors[:4] + [face['center']] + detected_face_colors[4:]
                captured_data[face['code']] = full_face
                print(f" Captured {face['name']}")
                time.sleep(0.5)
                break
            
            elif key == ord('q') or key == ord('Q'): 
                cap.release()
                cv2.destroyAllWindows()
                sys.exit() 
                
    
    cap.release()
    cv2.destroyAllWindows()
    return captured_data

if __name__ == "__main__":
    data = scan_cube()
    
    map_color_to_face = {'W':'U', 'R':'R', 'G':'F', 'Y':'D', 'O':'L', 'B':'B', '?':'U'}
    kociemba_string = ""
    for f in ['U', 'R', 'F', 'D', 'L', 'B']:
        for c in data[f]:
            kociemba_string += map_color_to_face[c]
            
    try:
        solution = kociemba.solve(kociemba_string)
        
        
        print(f"\n SOLUTION: {solution}")
        
        
        print("Place Cube (White Top, Green Front) & Press ENTER.")
        input()
        
        execute_solution(solution)
        
    except Exception as e:
        print(f"\n ERROR: {e}")