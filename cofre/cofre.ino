// Cofre com Reconhecimento Facial - Controle de LED RGB (2, 3, 4) e Buzzer (A0)
// Comandos recebidos pela porta Serial (9600 baud):
//   'Y' -> Processando / Cadastrando rosto (LED Amarelo)
//   'G' -> Sucesso: rosto original reconhecido (LED Verde + bipe de sucesso)
//   'R' -> Fraude: outro rosto detectado (LED Vermelho + bipe de fraude)
//   'O' -> Aguardando / Apagado (LED desligado)

const int PIN_RED = 2;
const int PIN_GREEN = 3;
const int PIN_BLUE = 4;
const int PIN_BUZZER = A0;

char lastCmd = '\0';

void setRGB(bool r, bool g, bool b) {
  // Para LED RGB cátodo comum: HIGH acende, LOW apaga.
  // Se o seu LED for ânodo comum, inverta HIGH e LOW.
  digitalWrite(PIN_RED, r ? HIGH : LOW);
  digitalWrite(PIN_GREEN, g ? HIGH : LOW);
  digitalWrite(PIN_BLUE, b ? HIGH : LOW);
}

void beepSuccess() {
  tone(PIN_BUZZER, 1000, 120);
  delay(150);
  tone(PIN_BUZZER, 1500, 220);
  delay(240);
  noTone(PIN_BUZZER);
}

void beepFraud() {
  for (int i = 0; i < 3; i++) {
    tone(PIN_BUZZER, 400, 150);
    delay(220);
  }
  noTone(PIN_BUZZER);
}

void setup() {
  pinMode(PIN_RED, OUTPUT);
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_BLUE, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  setRGB(false, false, false);
  noTone(PIN_BUZZER);

  Serial.begin(9600);
}

void loop() {
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    if (cmd == '\r' || cmd == '\n' || cmd == ' ') {
      return;
    }

    if (cmd >= 'a' && cmd <= 'z') {
      cmd = cmd - 'a' + 'A';
    }

    if (cmd == lastCmd) {
      return;
    }

    switch (cmd) {
      case 'Y':
        setRGB(true, true, false);  // Amarelo (processando)
        noTone(PIN_BUZZER);
        lastCmd = cmd;
        break;
      case 'G':
        setRGB(false, true, false); // Verde (sucesso)
        beepSuccess();
        lastCmd = cmd;
        break;
      case 'R':
        setRGB(true, false, false); // Vermelho (fraude)
        beepFraud();
        lastCmd = cmd;
        break;
      case 'O':
        setRGB(false, false, false); // Apagado
        noTone(PIN_BUZZER);
        lastCmd = cmd;
        break;
      default:
        break;
    }
  }
}
