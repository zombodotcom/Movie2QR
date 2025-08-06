#!/usr/bin/env python3
"""
Create a test video file for demonstrating the video2code system
"""

import cv2
import numpy as np
import os

def create_test_video():
    """Create a simple test video"""
    print("Creating test video...")
    
    # Video parameters
    width, height = 480, 360
    fps = 30
    duration = 5  # seconds
    total_frames = fps * duration
    
    # Create video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter('test_video.mp4', fourcc, fps, (width, height))
    
    # Generate frames
    for frame_num in range(total_frames):
        # Create a frame with moving text
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Add background gradient
        for y in range(height):
            color = int(255 * (y / height))
            frame[y, :] = [color, color//2, color//4]
        
        # Add moving text
        text = f"Frame {frame_num}/{total_frames}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 1
        color = (255, 255, 255)
        thickness = 2
        
        # Calculate text position (moving across screen)
        text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
        x = int((frame_num / total_frames) * (width - text_size[0]))
        y = height // 2
        
        cv2.putText(frame, text, (x, y), font, font_scale, color, thickness)
        
        # Add a moving circle
        circle_x = int((frame_num / total_frames) * width)
        circle_y = height // 4
        cv2.circle(frame, (circle_x, circle_y), 30, (0, 255, 0), -1)
        
        # Write frame
        out.write(frame)
        
        if frame_num % 30 == 0:
            print(f"   Frame {frame_num}/{total_frames}")
    
    out.release()
    print(f"Created test_video.mp4 ({total_frames} frames, {duration}s)")
    
    # Get file size
    file_size = os.path.getsize('test_video.mp4')
    print(f"File size: {file_size:,} bytes ({file_size/1024:.1f} KB)")

if __name__ == "__main__":
    create_test_video() 