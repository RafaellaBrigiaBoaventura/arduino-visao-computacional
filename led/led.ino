// Controle do LED RGB (portas 2, 3, 4) via Serial para reconhecimento de gestos
// Comandos recebidos pela porta Serial (9600 baud):
//   'R' -> Vermelho
//   'G' -> Verde
//   'B' -> Azul
//   'Y' -> Amarelo (Vermelho + Verde)
//   'C' -> Ciano (Verde + Azul)
//   'O' -> Apagado (Off)

const int PIN_RED = 2;
const int PIN_GREEN = 3;
const int PIN_BLUE = 4;
const int PIN_BUZZER = A0;

void setRGB(bool r, bool g, bool b) {
  // Para LED RGB cátodo comum: HIGH acende, LOW apaga.
  // Se o seu LED for ânodo comum, inverta HIGH e LOW.
  digitalWrite(PIN_RED, r ? HIGH : LOW);
  digitalWrite(PIN_GREEN, g ? HIGH : LOW);
  digitalWrite(PIN_BLUE, b ? HIGH : LOW);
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

    switch (cmd) {
      case 'R':
      case 'r':
        setRGB(true, false, false);
        break;
      case 'G':
      case 'g':
        setRGB(false, true, false);
        break;
      case 'B':
      case 'b':
        setRGB(false, false, true);
        break;
      case 'Y':
      case 'y':
        setRGB(true, true, false);
        break;
      case 'C':
      case 'c':
        setRGB(false, true, true);
        break;
      case 'O':
      case 'o':
        setRGB(false, false, false);
        break;
      default:
        // Ignora quebras de linha e outros caracteres
        break;
    }
  }
}
