#!/bin/bash

# Baa Baa Black Sheep - Video Assembly Script
# This script assembles all clips with audio into the final video

cd "/Users/squanchy/Projects/active/YT_AUTOMATION/baa_baa_black_sheep"

CLIPS_DIR="baa_baa_clips/videos"
AUDIO_DIR="audio_v2"
OUTPUT_DIR="output"
TEMP_DIR="temp_assembly"

# Create directories
mkdir -p "$OUTPUT_DIR" "$TEMP_DIR"

echo "=== Baa Baa Black Sheep Video Assembly ==="
echo ""

# Scene timings (in seconds) - from FINAL_EDITING_GUIDE
# Scene 1: 4 sec, Scene 2: 3 sec, Scene 3: 5 sec, Scene 4: 3 sec
# Scene 5: 3 sec, Scene 6: 5 sec, Scene 7: 4 sec = 27 total
DURATIONS=(4 3 5 3 3 5 4)

echo "Step 1: Trimming clips to correct durations..."

# Trim each clip to the correct duration
for i in {1..7}; do
    idx=$((i-1))
    dur=${DURATIONS[$idx]}
    input="$CLIPS_DIR/blabla${i}.mp4"
    output="$TEMP_DIR/trimmed_${i}.mp4"

    echo "  Trimming clip $i to ${dur}s..."
    ffmpeg -y -i "$input" -t "$dur" -c:v libx264 -preset fast -crf 18 -an "$output" -loglevel error
done

echo ""
echo "Step 2: Creating concat list..."

# Create concat file
cat > "$TEMP_DIR/concat_list.txt" << EOF
file 'trimmed_1.mp4'
file 'trimmed_2.mp4'
file 'trimmed_3.mp4'
file 'trimmed_4.mp4'
file 'trimmed_5.mp4'
file 'trimmed_6.mp4'
file 'trimmed_7.mp4'
EOF

echo "Step 3: Concatenating video clips..."

# Concatenate all trimmed clips (without audio)
ffmpeg -y -f concat -safe 0 -i "$TEMP_DIR/concat_list.txt" -c copy "$TEMP_DIR/video_only.mp4" -loglevel error

echo "Step 4: Combining audio tracks (song + CTA)..."

# Combine the two audio files
ffmpeg -y -i "$AUDIO_DIR/baa_baa_missmon.mp3" -i "$AUDIO_DIR/cta_maisie.mp3" \
    -filter_complex "[0:a][1:a]concat=n=2:v=0:a=1[out]" \
    -map "[out]" "$TEMP_DIR/combined_audio.mp3" -loglevel error

echo "Step 5: Merging video with audio..."

# Get video duration
VIDEO_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$TEMP_DIR/video_only.mp4")
AUDIO_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$TEMP_DIR/combined_audio.mp3")

echo "  Video duration: ${VIDEO_DUR}s"
echo "  Audio duration: ${AUDIO_DUR}s"

# Merge video and audio, trim to the shorter duration
ffmpeg -y -i "$TEMP_DIR/video_only.mp4" -i "$TEMP_DIR/combined_audio.mp3" \
    -c:v copy -c:a aac -b:a 192k \
    -shortest \
    "$OUTPUT_DIR/baa_baa_black_sheep_FINAL.mp4" -loglevel error

echo ""
echo "Step 6: Cleanup..."
rm -rf "$TEMP_DIR"

echo ""
echo "=== COMPLETE! ==="
echo ""
echo "Final video saved to:"
echo "  $OUTPUT_DIR/baa_baa_black_sheep_FINAL.mp4"
echo ""

# Show final video info
FINAL_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$OUTPUT_DIR/baa_baa_black_sheep_FINAL.mp4")
echo "Final duration: ${FINAL_DUR}s"
echo ""
echo "Open with: open '$OUTPUT_DIR/baa_baa_black_sheep_FINAL.mp4'"
