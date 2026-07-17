import numpy as np
import pandas as pd
import json
import os
import random
import time
import boto3
from ibm_watson import NaturalLanguageUnderstandingV1
from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
from decouple import config
from ibm_watson.natural_language_understanding_v1 \
    import Features, ClassificationsOptions
import speech_recognition as sr
import moviepy.editor as mp
import json



# def extext_video(fn):
#     # Load the video file
#     video_path = "./static/{fn}"
#     video = mp.VideoFileClip(video_path)

#     # Extract the audio from the video file
#     audio = video.audio

#     # Initialize the recognizer
#     r = sr.Recognizer()

#     # Extract speech from the audio
#     with sr.AudioFile(audio.fps, audio.nchannels, audio.bytes_per_sample, audio.duration) as source:
#         audio = r.record(source)

#     # Perform speech recognition
#     texts = r.recognize_google(audio)

#     # Create a dictionary to store the extracted text
#     print(texts)
#     return

    # Save the dictionary to a JSON file
    # with open('output.json', 'w') as f:
    #     json.dump(data, f)


# Accessing the environment variables stored in .env file
AWS_ACCESS_KEY_ID = config('aws_access_key_id')
AWS_SECRET_KEY = config('aws_secret_key')
MY_REGION = config('my_region')
BUCKET_NAME = config('bucket_name')
LANG_CODE = config('lang_code')
IBM_APIKEY = config('ibm_apikey')
IBM_URL  = config('ibm_url')

# Authenticate Watson Tone Analyzer
authenticator = IAMAuthenticator(IBM_APIKEY)
tone_analyzer = NaturalLanguageUnderstandingV1(version='2022-04-07',authenticator=authenticator)
tone_analyzer.set_service_url(IBM_URL)

# Create a resource service client by name using the default session. AWS Transcribe will transcribe files from S3 Storage
s3 = boto3.resource(service_name = "s3" , region_name = MY_REGION , aws_access_key_id = AWS_ACCESS_KEY_ID , 
                   aws_secret_access_key = AWS_SECRET_KEY)
                   
# For each transcription call, create a random job name
def random_job_name():
    characters = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
    return ''.join(random.choices(characters, k=10))

# Function to analyze video/audio files uploaded to S3 Bucket and return transcribed speech in json format using the Amazon Transcribe API
def extract_text(file_name):
    try:
        # Upload video to S3
        s3.Bucket(f"{BUCKET_NAME}").upload_file(Filename=f"./static/{file_name}", Key=file_name)
    except Exception as e:
        print(f"Error uploading file to S3: {e}")
        return None, None

    transcribe = boto3.Session(
        region_name=MY_REGION,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_KEY
    ).client("transcribe")

    random_job = random_job_name()
    file_format = "webm"
    job_uri = f"s3://{BUCKET_NAME}/{file_name}"
    job_name = file_name.split('.')[0] + random_job

    try:
        # Start transcription job
        transcribe.start_transcription_job(
            TranscriptionJobName=job_name,
            Media={'MediaFileUri': job_uri},
            MediaFormat=file_format,
            LanguageCode=LANG_CODE
        )

        # Wait for the transcription job to complete
        while True:
            status = transcribe.get_transcription_job(TranscriptionJobName=job_name)
            if status['TranscriptionJob']['TranscriptionJobStatus'] in ['COMPLETED', 'FAILED']:
                break
            time.sleep(5)

        if status['TranscriptionJob']['TranscriptionJobStatus'] == "COMPLETED":
            data = pd.read_json(status['TranscriptionJob']['Transcript']['TranscriptFileUri'])
            text = data['results']['transcripts'][0]['transcript']
            return text, data
        else:
            print("Transcription job failed.")
            return None, None
    except Exception as e:
        print(f"Error during transcription: {e}")
        return None, None
def extext_video(file_name):
    try:
        # Load the video file
        video_path = f"./static/{file_name}"
        video = mp.VideoFileClip(video_path)

        # Extract the audio and save it as a WAV file
        audio_path = f"./static/{file_name.split('.')[0]}.wav"
        video.audio.write_audiofile(audio_path)

        # Perform speech recognition
        recognizer = sr.Recognizer()
        with sr.AudioFile(audio_path) as source:
            audio = recognizer.record(source)
            text = recognizer.recognize_google(audio)
            print(f"Transcribed Text: {text}")
            return text
    except Exception as e:
        print(f"Error in video-to-text conversion: {e}")
        return None

# Tone analysis of the text obtained through Amazon Transcribe API
def analyze_tone(text):
    try:
        # Analyze tone using IBM Watson Tone Analyzer
        res = tone_analyzer.analyze(
            text=text,
            features=Features(classifications=ClassificationsOptions(model='tone-classifications-en-v1'))
        ).get_result()
        return res
    except Exception as e:
        print(f"Error in tone analysis: {e}")
        return None
