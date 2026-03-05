#include <AccelStepper.h>


#define X_STEP 54
#define X_DIR 55
#define X_EN 38
#define Y_STEP 60
#define Y_DIR 61
#define Y_EN 56
#define Z_STEP 46
#define Z_DIR 48
#define Z_EN 62
#define D_STEP 26
#define D_DIR 28
#define D_EN 24
#define R_STEP 36
#define R_DIR 34
#define R_EN 30

AccelStepper front(1, X_STEP, X_DIR);
AccelStepper Rear(1, Y_STEP, Y_DIR);
AccelStepper L_stepper(1, Z_STEP, Z_DIR);
AccelStepper down(1, D_STEP, D_DIR);
AccelStepper right(1, R_STEP, R_DIR);

int s90 = 49;
int margin = 4; 
int jerk_stps = 10;
float max_spd = 800.0;
float accel = 800.0;

void setup() {
  Serial.begin(9600);
  Serial.setTimeout(100);

  front.setEnablePin(X_EN);
  Rear.setEnablePin(Y_EN);
  L_stepper.setEnablePin(Z_EN);
  down.setEnablePin(D_EN);
  right.setEnablePin(R_EN);

  AccelStepper* m_arr[] = {&front, &Rear, &L_stepper, &down, &right};
  
  for(int i=0; i<5; i++) {
    m_arr[i]->setPinsInverted(false, false, true);
    m_arr[i]->setMaxSpeed(max_spd);
    m_arr[i]->setAcceleration(accel);
  }

  killAll();
  Serial.println("READY.");
}

void killAll() {
  front.disableOutputs();
  Rear.disableOutputs();
  L_stepper.disableOutputs();
  down.disableOutputs();
  right.disableOutputs();
}

// jerk do
void doJerk(AccelStepper &m) {
  float oldMax = m.maxSpeed();
  float oldAcc = m.acceleration();

  m.setMaxSpeed(2000.0);
  m.setAcceleration(3000.0);

  m.move(jerk_stps);
  m.runToPosition();
  m.move(-jerk_stps);
  m.runToPosition();

  m.setMaxSpeed(oldMax);
  m.setAcceleration(oldAcc);
  m.setCurrentPosition(0);
}

void stepIt(AccelStepper &m, int steps) {
  killAll(); 
  delay(10);
  m.enableOutputs();
  delay(50);
  doJerk(m);
  
  int adj = (steps > 0) ? (steps + margin) : (steps - margin);
  m.move(adj);
  m.runToPosition();
  m.disableOutputs();
}

//intermediate for u
void flipForU() {
  stepIt(right, s90);
  delay(50);
  stepIt(L_stepper, s90);
  delay(50);
  stepIt(front, s90 * 2);
  delay(50);
  stepIt(Rear, s90 * 2);
  delay(50);
  
  // undo
  stepIt(right, s90 * 3);
  delay(50);
  stepIt(L_stepper, s90 * 3);
  delay(50);
}

void runCmd(char move, int mult) {
  switch (move) {
    case 'R': stepIt(right, s90 * mult); break;
    case 'r': stepIt(right, (s90 * 3) * mult); break;
    case 'L': stepIt(L_stepper, s90 * mult); break;
    case 'l': stepIt(L_stepper, (s90 * 3) * mult); break;
    case 'F': stepIt(front, s90 * mult); break;
    case 'f': stepIt(front, (s90 * 3) * mult); break;
    case 'B': stepIt(Rear, s90 * mult); break;
    case 'b': stepIt(Rear, (s90 * 3) * mult); break;
    case 'D': stepIt(down, s90 * mult); break;
    case 'd': stepIt(down, (s90 * 3) * mult); break;
    case 'U':
    case 'u':
      Serial.print("U move x");
      Serial.println(mult);
      flipForU();
      stepIt(down, (move == 'U' ? s90 : s90 * 3) * mult);
      flipForU();
      break;
    default:
      break; 
  }
}

void loop() {
  if (Serial.available() > 0) {
    String seq = Serial.readStringUntil('\n');
    seq.trim();
    int len = seq.length();

    for (int i = 0; i < len; i++) {
      char c = seq.charAt(i);
      if (c == ' ') continue;

      // double moves
      if (i + 1 < len && c == seq.charAt(i + 1)) {
        runCmd(c, 2);
        i++; 
      } else {
        runCmd(c, 1);
      }
      delay(200);
    }
    Serial.println("Seq done.");
  }
}