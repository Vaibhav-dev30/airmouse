import urllib.request
import os

url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
filename = "c:/Projetcs/airmouse/hand_landmarker.task"

print(f"Downloading {filename}...")
try:
    urllib.request.urlretrieve(url, filename)
    print("Download complete.")
except Exception as e:
    print(f"Error: {e}")
