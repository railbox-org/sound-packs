import sys
import os
import pip
import re
import shutil
import argparse
from pydub import AudioSegment
from collections import defaultdict
try:
	import soundfile as sf
except:
	pip.main(['install', 'soundfile'])
	import soundfile as sf

# Specify the path to ffmpeg or avconv executable
ffmpeg_path = "C:\ffmpeg\\"

# Set the environment variable
os.environ["PATH"] += os.pathsep + os.path.dirname(ffmpeg_path)

def convert_ogg_files(in_path, out_path, otype, rate):
	for file_name in os.listdir(in_path):
		if file_name.endswith(".ogg"):
			print(f"File {file_name}")
			ogg_file = os.path.join(in_path, file_name)
			if not "ogg" in otype:
				file_name = file_name.replace(".ogg", ".wav")
			ogg_audio = AudioSegment.from_ogg(ogg_file)
			if ogg_audio.frame_rate != int(rate):
				def scale_loop_point(match):
					tag, value = match.groups()
					sample = int(value) + (tag == "C")
					sample = (sample * int(rate) + ogg_audio.frame_rate // 2) // ogg_audio.frame_rate
					if tag == "C":
						# C is inclusive; scale the exclusive end boundary instead.
						sample = max(1, sample) - 1
					return f"_{tag}{sample}"

				file_name = re.sub(r"_(B|C)(\d+)", scale_loop_point, file_name)
			out_file = os.path.join(out_path, file_name)
			out_audio = ogg_audio.set_channels(1).set_sample_width(2)
			if "ogg" in otype:
				out_audio.export(out_file, format="ogg", parameters=["-ar", str(rate)])
			elif "adpcm" in otype:
				out_audio = out_audio.set_frame_rate(int(rate))
				if "_LOOP" in file_name:
					samples = len(out_audio.raw_data) // out_audio.frame_width
					base = re.sub(r"_(?:T|L)\d+(?=_|$)", "", os.path.splitext(file_name)[0])
					out_file = os.path.join(out_path, f"{base}_L{samples}.wav")
				out_audio.export(out_file, format="wav", codec="adpcm_ima_wav")
			elif "wav" in otype:
				out_audio.export(out_file, format="wav", codec="pcm_s16le", parameters=["-ar", str(rate)])

def move_txt_files(in_path, out_path):
	for file_name in os.listdir(in_path):
		if file_name.endswith(".txt"):
			print(f"File {file_name}")
			src_file = os.path.join(in_path, file_name)
			dst_file = os.path.join(out_path, file_name)
			shutil.copy(src_file, dst_file)


def main(argv):
	#Parse arguments ######################################
	parser = argparse.ArgumentParser()
	parser.add_argument('path', help='Path to sound folder')
	parser.add_argument('--otype', choices=['wav', 'ogg' ,'adpcm'], default='ogg', help='Output file type')
	parser.add_argument('--rate', choices=['32000', '16000', 'all'], default='32000', help='Sample rate')
	args = parser.parse_args()

	raw_path = os.path.join(args.path, "_RAW")
	if not os.path.exists(raw_path):
		root_files = [file_name for file_name in os.listdir(args.path)
			if os.path.isfile(os.path.join(args.path, file_name))]
		if not root_files:
			print(f"No _RAW folder or source files found in {args.path}; skipping")
			return
		print("Moving original files to _RAW subfolder")
		os.makedirs(raw_path)
		for file_name in root_files:
			file_path = os.path.join(args.path, file_name)
			shutil.move(file_path, os.path.join(raw_path, file_name))

	if 'all' in args.rate:
		lowfi_path = os.path.join(args.path, "16kHz")
		os.makedirs(lowfi_path, exist_ok=True)
		convert_ogg_files(raw_path, lowfi_path, args.otype, 16000)
		move_txt_files(raw_path, lowfi_path)

		hifi_path = os.path.join(args.path, "32kHz")
		os.makedirs(hifi_path, exist_ok=True)
		convert_ogg_files(raw_path, hifi_path, args.otype, 32000)
		move_txt_files(raw_path, hifi_path)
	else:
		rate_name = f"{int(args.rate) // 1000}kHz"
		rate_path = os.path.join(args.path, rate_name)
		os.makedirs(rate_path, exist_ok=True)
		convert_ogg_files(raw_path, rate_path, args.otype, args.rate)
		move_txt_files(raw_path, rate_path)

if __name__ == "__main__":
	main(sys.argv[1:])