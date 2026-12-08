"""Reconhecimento de gestos com OpenCV + MediaPipe para controle de LED RGB no Arduino.

Mão direita:
  - 1 dedo  -> Vermelho ('R')
  - 2 dedos -> Verde ('G')
  - 3 dedos -> Azul ('B')
  - 4 dedos -> Amarelo ('Y')
  - 5 dedos -> Ciano ('C')
  - Mão fechada (0 dedos) -> Apagado ('O')
"""

import argparse
import math
import time
from pathlib import Path

import cv2
import mediapipe as mp
import serial
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

MODEL_PATH = Path(__file__).parent / "models" / "hand_landmarker.task"

# Conexões padrão dos 21 pontos da mão no MediaPipe
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),        # Polegar
    (0, 5), (5, 6), (6, 7), (7, 8),        # Indicador
    (5, 9), (9, 10), (10, 11), (11, 12),   # Médio
    (9, 13), (13, 14), (14, 15), (15, 16), # Anelar
    (13, 17), (17, 18), (18, 19), (19, 20),# Mínimo
    (0, 17),                               # Palma
]

GESTURE_MAP = {
    0: ("O", "APAGADO", (90, 90, 90)),
    1: ("R", "VERMELHO", (0, 0, 255)),
    2: ("G", "VERDE", (0, 200, 0)),
    3: ("B", "AZUL", (255, 80, 0)),
    4: ("Y", "AMARELO", (0, 255, 255)),
    5: ("C", "CIANO", (255, 255, 0)),
}


def dist(a, b) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def count_raised_fingers(landmarks) -> int:
    """Conta quantos dedos estão levantados (0 a 5) a partir dos 21 landmarks."""
    # Polegar: compara distância da ponta (4) até a base do mínimo (17) vs articulação (3) até (17)
    thumb_open = dist(landmarks[4], landmarks[17]) > dist(landmarks[3], landmarks[17]) * 1.15

    # Demais dedos: ponta (tip) acima da articulação intermediária (pip)
    finger_tips = (8, 12, 16, 20)
    finger_pips = (6, 10, 14, 18)
    other_fingers = sum(
        1 for tip, pip in zip(finger_tips, finger_pips) if landmarks[tip].y < landmarks[pip].y
    )

    return int(thumb_open) + other_fingers


def draw_hand_landmarks(frame, landmarks, color=(0, 255, 255)) -> None:
    """Desenha os pontos e conexões da mão no frame OpenCV."""
    h, w = frame.shape[:2]
    points = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]

    for start_idx, end_idx in HAND_CONNECTIONS:
        cv2.line(frame, points[start_idx], points[end_idx], (220, 220, 220), 2)

    for pt in points:
        cv2.circle(frame, pt, 4, color, -1)
        cv2.circle(frame, pt, 5, (0, 0, 0), 1)


def open_serial(port: str, baud: int):
    """Tenta abrir a conexão serial com o Arduino."""
    try:
        ser = serial.Serial(port, baud, timeout=1)
        time.sleep(2.0)  # Aguarda o reset automático do Arduino ao abrir a serial
        print(f"[Serial] Conectado em {port} ({baud} baud).")
        return ser
    except serial.SerialException as exc:
        print(f"[Serial] Aviso: não foi possível abrir {port}: {exc}")
        print("[Serial] Continuando apenas com visualização OpenCV.")
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Controle de LED RGB via gestos com OpenCV.")
    parser.add_argument("--port", default="COM5", help="Porta serial do Arduino (padrão: COM5)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud rate (padrão: 9600)")
    parser.add_argument("--camera", type=int, default=0, help="Índice da webcam (padrão: 0)")
    parser.add_argument("--no-serial", action="store_true", help="Executa sem conectar ao Arduino")
    args = parser.parse_args()

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Modelo não encontrado em {MODEL_PATH}. "
            "Verifique se o arquivo hand_landmarker.task está na pasta models/."
        )

    ser = None if args.no_serial else open_serial(args.port, args.baud)

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        if ser:
            ser.close()
        raise RuntimeError(f"Não foi possível abrir a webcam (índice {args.camera}).")

    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.6,
    )

    last_sent_cmd = None
    candidate_cmd = None
    stable_frames = 0
    required_stable_frames = 4
    current_label = "AGUARDANDO MAO DIREITA"
    current_color = (180, 180, 180)
    start_time = time.monotonic()

    print("Pressione 'q' ou 'ESC' na janela da câmera para sair.")

    with vision.HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Espelha o vídeo para que a mão direita real corresponda a "Right"
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            timestamp_ms = int((time.monotonic() - start_time) * 1000)

            result = landmarker.detect_for_video(mp_image, timestamp_ms)

            right_hand_fingers = None

            if result.hand_landmarks and result.handedness:
                for landmarks, handedness in zip(result.hand_landmarks, result.handedness):
                    hand_label = handedness[0].category_name  # "Right" ou "Left"
                    if hand_label == "Right":
                        right_hand_fingers = count_raised_fingers(landmarks)
                        draw_hand_landmarks(frame, landmarks, color=(0, 255, 0))
                    else:
                        draw_hand_landmarks(frame, landmarks, color=(150, 150, 150))

            if right_hand_fingers is not None:
                if right_hand_fingers in GESTURE_MAP:
                    cmd, label, color = GESTURE_MAP[right_hand_fingers]
                    if cmd == candidate_cmd:
                        stable_frames += 1
                    else:
                        candidate_cmd = cmd
                        stable_frames = 1

                    if stable_frames >= required_stable_frames:
                        current_label = f"{right_hand_fingers} DEDO(S) -> {label}"
                        current_color = color
                        if cmd != last_sent_cmd:
                            if ser and ser.is_open:
                                ser.write(cmd.encode("ascii"))
                            last_sent_cmd = cmd
                            print(f"[Gesto] {current_label} (cmd='{cmd}')")
                else:
                    current_label = f"{right_hand_fingers} DEDOS (NAO MAPEADO)"
                    current_color = (0, 200, 255)
            else:
                candidate_cmd = None
                stable_frames = 0

            # HUD informativo na tela
            cv2.rectangle(frame, (10, 10), (470, 110), (20, 20, 20), -1)
            cv2.rectangle(frame, (10, 10), (470, 110), current_color, 2)
            cv2.putText(
                frame,
                f"Estado: {current_label}",
                (22, 48),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                current_color,
                2,
            )
            serial_status = f"Arduino: {args.port}" if (ser and ser.is_open) else "Arduino: desconectado"
            cv2.putText(
                frame,
                f"{serial_status} | 'q' para sair",
                (22, 88),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (220, 220, 220),
                1,
            )

            cv2.imshow("Controle LED RGB por Gestos (Mao Direita)", frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break

    # Apaga o LED ao encerrar
    if ser and ser.is_open:
        ser.write(b"O")
        ser.close()

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
