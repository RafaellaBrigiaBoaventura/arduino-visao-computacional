"""Cofre com Reconhecimento Facial usando OpenCV (YuNet + SFace) e Arduino.

Fluxo:
  1. Ao abrir a câmera, entra em modo PROCESSANDO (LED Amarelo) e salva
     o embedding do primeiro rosto identificado com nitidez.
  2. Monitora os rostos que aparecem na câmera:
     - Rosto original  -> LED Verde + bipe de sucesso ('G')
     - Outro rosto     -> LED Vermelho + bipe de fraude ('R')
     - Processando     -> LED Amarelo ('Y')
     - Sem rosto       -> LED Apagado ('O')
"""

import argparse
import time
from pathlib import Path

import cv2
import serial

MODELS_DIR = Path(__file__).parent / "models"
YUNET_PATH = MODELS_DIR / "face_detection_yunet_2023mar.onnx"
SFACE_PATH = MODELS_DIR / "face_recognition_sface_2021dec.onnx"


def open_serial(port: str, baud: int):
    """Tenta abrir a conexão serial com o Arduino."""
    try:
        ser = serial.Serial(port, baud, timeout=1)
        time.sleep(2.0)  # Aguarda o reset automático do Arduino
        print(f"[Serial] Conectado em {port} ({baud} baud).")
        return ser
    except serial.SerialException as exc:
        print(f"[Serial] Aviso: não foi possível abrir {port}: {exc}")
        print("[Serial] Continuando apenas com visualização OpenCV.")
        return None


def send_cmd(ser, cmd: str, last_cmd: str | None) -> str:
    """Envia comando para o Arduino apenas quando o estado mudar."""
    if cmd != last_cmd:
        if ser and ser.is_open:
            ser.write(cmd.encode("ascii"))
        print(f"[Arduino] cmd='{cmd}'")
    return cmd


def main() -> None:
    parser = argparse.ArgumentParser(description="Cofre com reconhecimento facial via OpenCV.")
    parser.add_argument("--port", default="COM5", help="Porta serial do Arduino (padrão: COM5)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud rate (padrão: 9600)")
    parser.add_argument("--camera", type=int, default=0, help="Índice da webcam (padrão: 0)")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.363,
        help="Limiar de similaridade cosseno SFace (padrão: 0.363)",
    )
    parser.add_argument("--no-serial", action="store_true", help="Executa sem conectar ao Arduino")
    args = parser.parse_args()

    if not YUNET_PATH.exists() or not SFACE_PATH.exists():
        raise FileNotFoundError(
            "Modelos YuNet/SFace não encontrados na pasta models/. "
            "Verifique face_detection_yunet_2023mar.onnx e face_recognition_sface_2021dec.onnx."
        )

    ser = None if args.no_serial else open_serial(args.port, args.baud)

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        if ser:
            ser.close()
        raise RuntimeError(f"Não foi possível abrir a webcam (índice {args.camera}).")

    detector = cv2.FaceDetectorYN.create(
        str(YUNET_PATH),
        "",
        (320, 320),
        score_threshold=0.85,
        nms_threshold=0.3,
        top_k=5000,
    )
    recognizer = cv2.FaceRecognizerSF.create(str(SFACE_PATH), "")

    original_feature = None
    enroll_frames = 0
    required_enroll_frames = 5

    last_cmd = send_cmd(ser, "Y", None)
    candidate_cmd = None
    stable_frames = 0
    required_stable_frames = 3
    no_face_frames = 0

    status_text = "PROCESSANDO: MOSTRE O ROSTO ORIGINAL"
    status_color = (0, 255, 255)  # Amarelo (BGR)

    print("Controles: 'r' para recadastrar rosto original | 'q' ou 'ESC' para sair.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        detector.setInputSize((w, h))

        _, faces = detector.detect(frame)

        if faces is not None and len(faces) > 0:
            no_face_frames = 0
            # Seleciona o rosto principal (maior área)
            face = max(faces, key=lambda f: f[2] * f[3])
            x, y, fw, fh = map(int, face[:4])

            if original_feature is None:
                # Fase de cadastro do primeiro rosto (LED Amarelo)
                last_cmd = send_cmd(ser, "Y", last_cmd)
                enroll_frames += 1
                status_text = f"CADASTRANDO ROSTO ({enroll_frames}/{required_enroll_frames})..."
                status_color = (0, 255, 255)
                cv2.rectangle(frame, (x, y), (x + fw, y + fh), (0, 255, 255), 2)

                if enroll_frames >= required_enroll_frames:
                    aligned = recognizer.alignCrop(frame, face)
                    original_feature = recognizer.feature(aligned)
                    print("[Cofre] Rosto original salvo com sucesso!")
                    last_cmd = send_cmd(ser, "G", last_cmd)
                    status_text = "ROSTO ORIGINAL CADASTRADO!"
                    status_color = (0, 220, 0)
            else:
                # Fase de monitoramento: compara cada rosto com o original
                aligned = recognizer.alignCrop(frame, face)
                current_feature = recognizer.feature(aligned)
                score = recognizer.match(
                    original_feature,
                    current_feature,
                    cv2.FaceRecognizerSF_FR_COSINE,
                )

                is_match = score >= args.threshold
                next_cmd = "G" if is_match else "R"

                if next_cmd == candidate_cmd:
                    stable_frames += 1
                else:
                    candidate_cmd = next_cmd
                    stable_frames = 1
                    # Sinaliza amarelo enquanto estabiliza a troca de estado
                    if last_cmd != next_cmd:
                        last_cmd = send_cmd(ser, "Y", last_cmd)
                        status_text = "PROCESSANDO..."
                        status_color = (0, 255, 255)

                if stable_frames >= required_stable_frames:
                    last_cmd = send_cmd(ser, next_cmd, last_cmd)
                    if is_match:
                        status_text = f"ACESSO LIBERADO (score={score:.2f})"
                        status_color = (0, 220, 0)
                    else:
                        status_text = f"FRAUDE DETECTADA! (score={score:.2f})"
                        status_color = (0, 0, 255)

                cv2.rectangle(frame, (x, y), (x + fw, y + fh), status_color, 2)
        else:
            no_face_frames += 1
            candidate_cmd = None
            stable_frames = 0
            if original_feature is None:
                enroll_frames = 0
                last_cmd = send_cmd(ser, "Y", last_cmd)
                status_text = "PROCESSANDO: MOSTRE O ROSTO ORIGINAL"
                status_color = (0, 255, 255)
            elif no_face_frames >= 10:
                last_cmd = send_cmd(ser, "O", last_cmd)
                status_text = "AGUARDANDO ROSTO..."
                status_color = (180, 180, 180)

        # HUD informativo
        cv2.rectangle(frame, (10, 10), (540, 105), (20, 20, 20), -1)
        cv2.rectangle(frame, (10, 10), (540, 105), status_color, 2)
        cv2.putText(
            frame,
            status_text,
            (22, 48),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.72,
            status_color,
            2,
        )
        serial_status = f"Arduino: {args.port}" if (ser and ser.is_open) else "Arduino: desconectado"
        cv2.putText(
            frame,
            f"{serial_status} | 'r' recadastrar | 'q' sair",
            (22, 86),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (220, 220, 220),
            1,
        )

        cv2.imshow("Cofre - Reconhecimento Facial", frame)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        elif key == ord("r"):
            original_feature = None
            enroll_frames = 0
            candidate_cmd = None
            stable_frames = 0
            last_cmd = send_cmd(ser, "Y", last_cmd)
            print("[Cofre] Cadastro resetado. Mostre o novo rosto original.")

    if ser and ser.is_open:
        ser.write(b"O")
        ser.close()

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
