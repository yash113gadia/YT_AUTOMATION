#!/bin/bash

# Baa Baa Black Sheep - Video Assembly V3 (Simple even distribution)

cd "/Users/squanchy/Projects/active/YT_AUTOMATION/baa_baa_black_sheep"

CLIPS_DIR="baa_baa_clips/videos"
AUDIO_DIR="audio_v2"
OUTPUT_DIR="output"
TEMP_DIR="temp_assembly"

mkdir -p "$OUTPUT_DIR" "$TEMP_DIR"

echo "=== Baa Baa Black Sheep Video Assembly V3 ==="
echo ""

# Combine audio first
echo "Step 1: Combining audio..."
ffmpeg -y -i "$AUDIO_DIR/baa_baa_missmon.mp3" -i "$AUDIO_DIR/cta_maisie.mp3" \
    -filter_complex "[0:a][1:a]concat=n=2:v=0:a=1[out]" \
    -map "[out]" "$TEMP_DIR/combined_audio.mp3" -loglevel error

TOTAL_AUDIO=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$TEMP_DIR/combined_audio.mp3")
echo "  Audio duration: ${TOTAL_AUDIO}s"

# Calculate even clip duration (7 clips for total audio length)
CLIP_DUR=$(echo "scale=4; $TOTAL_AUDIO / 7" | bc)
echo "  Each clip duration: ${CLIP_DUR}s"

echo ""
echo "Step 2: Trimming clips to even durations..."

for i in {1..7}; do
    echo "  Processing clip $i..."
    ffmpeg -y -i "$CLIPS_DIR/blabla${i}.mp4" \
        -t "$CLIP_DUR" \
        -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=24" \
        -c:v libx264 -preset fast -crf 18 -an \
        "$TEMP_DIR/clip_${i}.mp4" -loglevel error
done

echo ""
echo "Step 3: Concatenating clips..."

cat > "$TEMP_DIR/concat.txt" << EOF
file 'clip_1.mp4'
file 'clip_2.mp4'
file 'clip_3.mp4'
file 'clip_4.mp4'
file 'clip_5.mp4'
file 'clip_6.mp4'
file 'clip_7.mp4'
EOF

ffmpeg -y -f concat -safe 0 -i "$TEMP_DIR/concat.txt" \
    -c copy "$TEMP_DIR/video_only.mp4" -loglevel error

VIDEO_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$TEMP_DIR/video_only.mp4")
echo "  Video duration: ${VIDEO_DUR}s"

echo ""
echo "Step 4: Adding audio..."

ffmpeg -y \
    -i "$TEMP_DIR/video_only.mp4" \
    -i "$TEMP_DIR/combined_audio.mp3" \
    -c:v copy -c:a aac -b:a 192k \
    -shortest \
    "$OUTPUT_DIR/baa_baa_black_sheep_v3.mp4" -loglevel error

echo ""
echo "Step 5: Cleanup..."
rm -rf "$TEMP_DIR"

FINAL_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$OUTPUT_DIR/baa_baa_black_sheep_v3.mp4")

echo ""
echo "=== COMPLETE! ==="
echo "Output: output/baa_baa_black_sheep_v3.mp4"
echo "Duration: ${FINAL_DUR}s"
echo ""
echo "Opening video..."
open "$OUTPUT_DIR/baa_baa_black_sheep_v3.mp4"
