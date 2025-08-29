import cv2
import os
import sklearn

# Path to your folder with A-Z sign images
folder_path = "letter_images"

# Load all images into a dictionary with labels
images = {}
for file in os.listdir(folder_path):
    if file.endswith(".jpg") or file.endswith(".png"):
        label = os.path.splitext(file)[0].upper()  # e.g. a.jpg -> 'A'
        img = cv2.imread(os.path.join(folder_path, file), cv2.IMREAD_GRAYSCALE)
        if img is not None:
            images[label] = cv2.resize(img, (200, 200))  # resize for consistency

# Start webcam
cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    roi = cv2.resize(gray, (200, 200))  # same size as stored images

    detected = "No Match"
    for label, img in images.items():
        diff = cv2.absdiff(img, roi)
        score = diff.sum()
        if score < 500000:  # threshold (adjust if needed)
            detected = label
            break

    cv2.putText(frame, f"Detected: {detected}", (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.imshow("Sign-to-Text", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
