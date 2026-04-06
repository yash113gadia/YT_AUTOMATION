#!/bin/bash

# Baa Baa Black Sheep - Video Assembly V2 (with crossfades)
# Uses smooth transitions to make sync more natural

cd "/Users/squanchy/Projects/active/YT_AUTOMATION/baa_baa_black_sheep"

CLIPS_DIR="baa_baa_clips/videos"
AUDIO_DIR="audio_v2"
OUTPUT_DIR="output"
TEMP_DIR="temp_assembly"

mkdir -p "$OUTPUT_DIR" "$TEMP_DIR"

echo "=== Baa Baa Black Sheep Video Assembly V2 ==="
echo ""

# Audio analysis shows:
# - 0.53s intro silence
# - Song ends around 20.8s
# - Total: 23s
# With CTA: 27.4s total

# Adjusted timing to account for intro and actual lyric flow:
# The song structure is roughly:
# 0.0-0.5: Intro
# 0.5-4.5: "Baa baa black sheep" (Scene 1)
# 4.5-7.5: "have you any wool?" (Scene 2)
# 7.5-11.5: "Yes sir, yes sir, three bags full" (Scene 3)
# 11.5-14.0: "One for the master" (Scene 4)
# 14.0-16.5: "one for the dame" (Scene 5)
# 16.5-21.0: "and one for the little boy who lives down the lane" (Scene 6)
# 21.0-27.4: CTA (Scene 7)

# Adjusted durations (must sum to ~27.4s)
DURATIONS=(4.0 3.0 4.0 2.5 2.5 4.5 6.4)

echo "Step 1: Combining audio tracks first..."
ffmpeg -y -i "$AUDIO_DIR/baa_baa_missmon.mp3" -i "$AUDIO_DIR/cta_maisie.mp3" \
    -filter_complex "[0:a][1:a]concat=n=2:v=0:a=1[out]" \
    -map "[out]" "$TEMP_DIR/combined_audio.mp3" -loglevel error

TOTAL_AUDIO=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$TEMP_DIR/combined_audio.mp3")
echo "  Total audio duration: ${TOTAL_AUDIO}s"

echo ""
echo "Step 2: Creating video with crossfade transitions..."

# Use complex filtergraph for smooth crossfades
# Each clip fades into the next over 0.5 seconds
FADE_DUR=0.5

# Build the complex filter
# First, scale and set framerate for all clips
FILTER=""
for i in {0..6}; do
    FILTER+="[${i}:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=24,setsar=1[v${i}];"
done

# Now create the crossfade chain
# Clip timings (start time for each clip in the final video)
START_TIMES=(0 3.5 6.0 9.5 11.5 13.5 17.5)

# Use xfade for smooth transitions
FILTER+="[v0][v1]xfade=transition=fade:duration=${FADE_DUR}:offset=3.5[x01];"
FILTER+="[x01][v2]xfade=transition=fade:duration=${FADE_DUR}:offset=6.0[x02];"
FILTER+="[x02][v3]xfade=transition=fade:duration=${FADE_DUR}:offset=9.5[x03];"
FILTER+="[x03][v4]xfade=transition=fade:duration=${FADE_DUR}:offset=11.5[x04];"
FILTER+="[x04][v5]xfade=transition=fade:duration=${FADE_DUR}:offset=13.5[x05];"
FILTER+="[x05][v6]xfade=transition=fade:duration=${FADE_DUR}:offset=17.5[vout]"

echo "  Applying crossfade transitions..."

ffmpeg -y \
    -i "$CLIPS_DIR/blabla1.mp4" \
    -i "$CLIPS_DIR/blabla2.mp4" \
    -i "$CLIPS_DIR/blabla3.mp4" \
    -i "$CLIPS_DIR/blabla4.mp4" \
    -i "$CLIPS_DIR/blabla5.mp4" \
    -i "$CLIPS_DIR/blabla6.mp4" \
    -i "$CLIPS_DIR/blabla7.mp4" \
    -filter_complex "$FILTER" \
    -map "[vout]" \
    -c:v libx264 -preset fast -crf 18 \
    -t "$TOTAL_AUDIO" \
    "$TEMP_DIR/video_crossfade.mp4" \
    -loglevel warning

echo ""
echo "Step 3: Adding audio..."

ffmpeg -y \
    -i "$TEMP_DIR/video_crossfade.mp4" \
    -i "$TEMP_DIR/combined_audio.mp3" \
    -c:v copy -c:a aac -b:a 192k \
    -shortest \
    "$OUTPUT_DIR/baa_baa_black_sheep_v2.mp4" \
    -loglevel warning

echo ""
echo "Step 4: Cleanup..."
rm -rf "$TEMP_DIR"

FINAL_DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$OUTPUT_DIR/baa_baa_black_sheep_v2.mp4")

echo ""
echo "=== COMPLETE! ==="
echo "Output: output/baa_baa_black_sheep_v2.mp4"
echo "Duration: ${FINAL_DUR}s"
