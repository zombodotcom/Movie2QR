#!/usr/bin/env python3
"""
Single Image Movie Encoder
Multiple approaches to encode an entire movie into a single scannable image
"""

import os
import sys
import math
import json
import base64
import hashlib
import subprocess
import struct
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from enum import Enum
import io

try:
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
except ImportError:
    print("Please install: pip install Pillow numpy")
    sys.exit(1)


class EncodingMethod(Enum):
    """Different methods to encode a movie into a single image"""
    ULTRA_DENSE_PIXELS = "pixels"      # Every pixel stores data
    SPECTRAL_ENCODING = "spectral"     # Frequency domain encoding
    SPIRAL_DATAMATRIX = "spiral"       # Spiral pattern reading
    HOLOGRAPHIC_STYLE = "holographic"  # Interference patterns
    DNA_INSPIRED = "dna"               # Base-4 color encoding
    STEREOGRAM = "stereogram"          # Hidden in 3D image


class UltraDensePixelEncoder:
    """
    Maximum density: Every single pixel stores movie data
    Theoretical capacity: 100MB+ on a large poster
    """
    
    def __init__(self, target_size=(10000, 10000)):
        """
        Initialize ultra-dense encoder
        
        Args:
            target_size: Image dimensions (width, height)
        """
        self.width, self.height = target_size
        self.total_pixels = self.width * self.height
        # 3 bytes per pixel (RGB), but reserve some for metadata
        self.capacity = (self.total_pixels * 3) - 1024  # Reserve 1KB for header
        
    def encode(self, movie_data: bytes) -> Image.Image:
        """
        Encode movie into every pixel of the image
        
        Args:
            movie_data: Compressed movie bytes
            
        Returns:
            PIL Image with encoded data
        """
        print(f"Encoding {len(movie_data):,} bytes into {self.width}x{self.height} image")
        print(f"Maximum capacity: {self.capacity:,} bytes")
        
        if len(movie_data) > self.capacity:
            print(f"Warning: Data exceeds capacity by {len(movie_data) - self.capacity:,} bytes")
        
        # Create image
        img = Image.new('RGB', (self.width, self.height))
        pixels = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        
        # Encode header (first row)
        header = struct.pack('>QQ', 0x4D4F5649453D3344, len(movie_data))  # "MOVIE=3D" magic + size
        
        # Fill pixels with data
        all_data = header + movie_data
        data_idx = 0
        
        for y in range(self.height):
            for x in range(self.width):
                if data_idx < len(all_data):
                    # Get next 3 bytes for RGB
                    r = all_data[data_idx] if data_idx < len(all_data) else 0
                    g = all_data[data_idx + 1] if data_idx + 1 < len(all_data) else 0
                    b = all_data[data_idx + 2] if data_idx + 2 < len(all_data) else 0
                    pixels[y, x] = [r, g, b]
                    data_idx += 3
                else:
                    # Random noise for remaining pixels (makes it look cooler)
                    pixels[y, x] = np.random.randint(0, 256, 3)
        
        # Convert to image
        img = Image.fromarray(pixels)
        
        # Add subtle border for alignment
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, self.width-1, self.height-1], outline=(255, 0, 255), width=1)
        
        return img
    
    def decode(self, img: Image.Image) -> bytes:
        """Decode movie from image pixels"""
        pixels = np.array(img)
        
        # Extract all RGB values
        data = []
        for y in range(img.height):
            for x in range(img.width):
                data.extend(pixels[y, x][:3])  # RGB values
        
        # Read header
        header_bytes = bytes(data[:16])
        magic, size = struct.unpack('>QQ', header_bytes)
        
        if magic != 0x4D4F5649453D3344:
            raise ValueError("Invalid magic number")
        
        # Extract movie data
        movie_data = bytes(data[16:16+size])
        return movie_data


class SpectralEncoder:
    """
    Encode data in frequency domain using 2D FFT
    More robust to printing/scanning distortions
    """
    
    def __init__(self, size=4096):
        self.size = size
        # Usable frequencies (avoid DC and high frequencies)
        self.usable_coeffs = (size * size) // 4
        self.capacity = self.usable_coeffs * 2  # Real and imaginary parts
        
    def encode(self, movie_data: bytes) -> Image.Image:
        """Encode movie in frequency domain"""
        print(f"Spectral encoding {len(movie_data):,} bytes")
        
        # Create frequency domain representation
        freq_data = np.zeros((self.size, self.size), dtype=np.complex128)
        
        # Convert movie data to frequency coefficients
        data_floats = np.frombuffer(movie_data, dtype=np.uint8).astype(np.float32)
        data_floats = data_floats / 128.0 - 1.0  # Normalize to [-1, 1]
        
        # Fill frequency domain (symmetric for real output)
        idx = 0
        for y in range(self.size//4, 3*self.size//4):
            for x in range(self.size//4, 3*self.size//4):
                if idx < len(data_floats)-1:
                    freq_data[y, x] = data_floats[idx] + 1j * data_floats[idx+1]
                    # Symmetric conjugate for real output
                    freq_data[-y, -x] = data_floats[idx] - 1j * data_floats[idx+1]
                    idx += 2
        
        # Inverse FFT to get spatial domain
        spatial = np.fft.ifft2(freq_data).real
        
        # Normalize to image range
        spatial = ((spatial - spatial.min()) / (spatial.max() - spatial.min()) * 255).astype(np.uint8)
        
        # Create RGB image with redundancy
        img = Image.fromarray(np.stack([spatial, spatial, spatial], axis=2))
        
        return img


class SpiralDataMatrixEncoder:
    """
    Encode data in a spiral pattern from center outward
    Natural reading pattern, artistic appearance
    """
    
    def __init__(self, size=8192):
        self.size = size
        self.capacity = size * size * 3  # RGB channels
        
    def encode(self, movie_data: bytes) -> Image.Image:
        """Encode movie in spiral pattern"""
        print(f"Spiral encoding {len(movie_data):,} bytes")
        
        img = Image.new('RGB', (self.size, self.size), (128, 128, 128))
        pixels = img.load()
        
        # Generate spiral coordinates
        def spiral_coords(n):
            x = y = n // 2
            dx, dy = 0, -1
            coords = []
            
            for _ in range(n * n):
                if (-n/2 < x <= n/2) and (-n/2 < y <= n/2):
                    coords.append((x + n//2, y + n//2))
                
                if x == y or (x < 0 and x == -y) or (x > 0 and x == 1-y):
                    dx, dy = -dy, dx
                x, y = x + dx, y + dy
            
            return coords
        
        # Encode data in spiral
        coords = spiral_coords(self.size)
        data_idx = 0
        
        # Add header at center
        header = struct.pack('>I', len(movie_data))
        all_data = header + movie_data
        
        for x, y in coords:
            if data_idx < len(all_data):
                r = all_data[data_idx] if data_idx < len(all_data) else 0
                g = all_data[data_idx + 1] if data_idx + 1 < len(all_data) else 0
                b = all_data[data_idx + 2] if data_idx + 2 < len(all_data) else 0
                pixels[x, y] = (r, g, b)
                data_idx += 3
            else:
                # Gradient fade for unused pixels
                dist = math.sqrt((x - self.size/2)**2 + (y - self.size/2)**2)
                val = int(128 + 127 * math.sin(dist / 50))
                pixels[x, y] = (val, val, val)
        
        return img


class DNAInspiredEncoder:
    """
    Encode using DNA-like base-4 system with color quarters
    Each pixel divided into 4 colored quadrants (A,T,G,C)
    """
    
    def __init__(self, size=8192):
        self.size = size
        self.bases = {
            0: (255, 0, 0),     # Adenine - Red
            1: (0, 255, 0),     # Thymine - Green  
            2: (0, 0, 255),     # Guanine - Blue
            3: (255, 255, 0),   # Cytosine - Yellow
        }
        # Each pixel encodes 1 byte (4 base-4 digits)
        self.capacity = size * size
        
    def encode(self, movie_data: bytes) -> Image.Image:
        """Encode movie as DNA-like color patterns"""
        print(f"DNA-inspired encoding {len(movie_data):,} bytes")
        
        # Create high-res image (2x2 subpixels per data pixel)
        img_size = self.size * 2
        img = Image.new('RGB', (img_size, img_size))
        pixels = img.load()
        
        data_idx = 0
        for y in range(0, img_size, 2):
            for x in range(0, img_size, 2):
                if data_idx < len(movie_data):
                    byte_val = movie_data[data_idx]
                    
                    # Convert byte to 4 base-4 digits
                    bases = [
                        (byte_val >> 6) & 0b11,
                        (byte_val >> 4) & 0b11,
                        (byte_val >> 2) & 0b11,
                        byte_val & 0b11
                    ]
                    
                    # Set 2x2 quadrants
                    pixels[x, y] = self.bases[bases[0]]          # Top-left
                    pixels[x+1, y] = self.bases[bases[1]]        # Top-right
                    pixels[x, y+1] = self.bases[bases[2]]        # Bottom-left
                    pixels[x+1, y+1] = self.bases[bases[3]]      # Bottom-right
                    
                    data_idx += 1
                else:
                    # Checker pattern for unused space
                    for dx in range(2):
                        for dy in range(2):
                            pixels[x+dx, y+dy] = (64, 64, 64)
        
        return img


class HolographicStyleEncoder:
    """
    Create interference pattern-like encoding
    Similar to how holograms store 3D information in 2D
    """
    
    def __init__(self, size=4096):
        self.size = size
        self.capacity = size * size // 2  # Conservative estimate
        
    def encode(self, movie_data: bytes) -> Image.Image:
        """Encode as holographic interference patterns"""
        print(f"Holographic-style encoding {len(movie_data):,} bytes")
        
        # Create multiple wave patterns
        img_array = np.zeros((self.size, self.size, 3), dtype=np.uint8)
        
        # Convert data to phase and amplitude information
        num_waves = min(1000, len(movie_data) // 8)
        
        for i in range(num_waves):
            if i * 8 < len(movie_data):
                # Extract parameters from data
                idx = i * 8
                x_freq = movie_data[idx] / 255.0 * 50
                y_freq = movie_data[idx+1] / 255.0 * 50
                phase = movie_data[idx+2] / 255.0 * 2 * np.pi
                amplitude = movie_data[idx+3] / 255.0
                
                # Generate wave pattern
                x = np.arange(self.size)
                y = np.arange(self.size)
                xx, yy = np.meshgrid(x, y)
                
                wave = amplitude * np.sin(xx * x_freq / self.size * 2 * np.pi + 
                                         yy * y_freq / self.size * 2 * np.pi + 
                                         phase)
                
                # Add to channels
                channel = i % 3
                img_array[:, :, channel] += (wave * 127 + 128).astype(np.uint8)
        
        # Normalize
        img_array = np.clip(img_array, 0, 255)
        
        return Image.fromarray(img_array)


class SingleImageMovieEncoder:
    """
    Main encoder that compresses and encodes a movie into a single image
    """
    
    def __init__(self, video_path: str, method: EncodingMethod = EncodingMethod.ULTRA_DENSE_PIXELS):
        self.video_path = Path(video_path)
        self.method = method
        self.output_dir = Path("single_image_output")
        self.output_dir.mkdir(exist_ok=True)
        
    def compress_video_extreme(self, target_kb: int = 100) -> bytes:
        """
        Extremely compress video to fit in image
        
        Args:
            target_kb: Target size in kilobytes
            
        Returns:
            Compressed video as bytes
        """
        print(f"Extremely compressing {self.video_path.name} to ~{target_kb}KB")
        
        temp_output = self.output_dir / "ultra_compressed.mp4"
        
        # Calculate extremely low bitrate
        probe_cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(self.video_path)
        ]
        
        try:
            duration = float(subprocess.check_output(probe_cmd).decode().strip())
        except:
            duration = 60  # Assume 60 seconds if can't determine
        
        target_bits = target_kb * 8 * 1024
        total_bitrate = int(target_bits / duration)
        video_bitrate = int(total_bitrate * 0.9)
        audio_bitrate = int(total_bitrate * 0.1)
        
        # Extreme compression settings
        cmd = [
            "ffmpeg", "-i", str(self.video_path),
            "-c:v", "libx264",
            "-preset", "veryslow",
            "-crf", "51",  # Maximum compression
            "-vf", "scale=64:48",  # Tiny resolution
            "-r", "5",  # 5 fps
            "-b:v", f"{video_bitrate}",
            "-maxrate", f"{video_bitrate}",
            "-bufsize", f"{video_bitrate//2}",
            "-c:a", "aac",
            "-b:a", f"{audio_bitrate}",
            "-ac", "1",  # Mono
            "-ar", "8000",  # Very low sample rate
            "-y", str(temp_output)
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            with open(temp_output, 'rb') as f:
                compressed_data = f.read()
            
            print(f"Compressed to {len(compressed_data):,} bytes ({len(compressed_data)/1024:.1f}KB)")
            return compressed_data
            
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("FFmpeg compression failed, using first 100KB of original")
            with open(self.video_path, 'rb') as f:
                return f.read(target_kb * 1024)
    
    def calculate_optimal_size(self, data_size: int) -> Tuple[int, int]:
        """Calculate optimal image dimensions for data size"""
        # 3 bytes per pixel (RGB)
        pixels_needed = math.ceil(data_size / 3)
        
        # Try to make roughly square
        side = int(math.sqrt(pixels_needed))
        
        # Round up to nearest 100 for cleaner dimensions
        side = ((side + 99) // 100) * 100
        
        # Ensure it's big enough
        while side * side * 3 < data_size:
            side += 100
        
        return (side, side)
    
    def generate_all_formats(self, video_data: bytes) -> Dict:
        """Generate the movie in all encoding formats"""
        results = {}
        
        for method in EncodingMethod:
            print(f"\n{'='*60}")
            print(f"Generating {method.value} encoding...")
            print(f"{'='*60}")
            
            if method == EncodingMethod.ULTRA_DENSE_PIXELS:
                size = self.calculate_optimal_size(len(video_data))
                encoder = UltraDensePixelEncoder(size)
                img = encoder.encode(video_data)
                
            elif method == EncodingMethod.SPECTRAL_ENCODING:
                encoder = SpectralEncoder()
                # Truncate data if too large
                max_size = encoder.capacity
                if len(video_data) > max_size:
                    print(f"Truncating to {max_size} bytes for spectral encoding")
                    truncated = video_data[:max_size]
                else:
                    truncated = video_data
                img = encoder.encode(truncated)
                
            elif method == EncodingMethod.SPIRAL_DATAMATRIX:
                encoder = SpiralDataMatrixEncoder()
                img = encoder.encode(video_data)
                
            elif method == EncodingMethod.DNA_INSPIRED:
                encoder = DNAInspiredEncoder()
                img = encoder.encode(video_data)
                
            elif method == EncodingMethod.HOLOGRAPHIC_STYLE:
                encoder = HolographicStyleEncoder()
                img = encoder.encode(video_data)
                
            else:
                continue
            
            # Save image
            output_path = self.output_dir / f"movie_{method.value}.png"
            img.save(output_path, "PNG", compress_level=0)  # No compression for data integrity
            
            # Calculate stats
            file_size = output_path.stat().st_size
            results[method.value] = {
                'path': str(output_path),
                'dimensions': f"{img.width}x{img.height}",
                'pixels': img.width * img.height,
                'file_size': file_size,
                'compression_ratio': len(video_data) / file_size
            }
            
            print(f"Saved: {output_path}")
            print(f"Dimensions: {img.width}x{img.height}")
            print(f"File size: {file_size:,} bytes")
        
        return results
    
    def create_hybrid_poster(self, video_data: bytes) -> Image.Image:
        """
        Create a poster combining multiple encoding methods
        Like a Rosetta Stone for the movie
        """
        print("\nCreating hybrid poster with multiple encodings...")
        
        # Create smaller versions of each encoding
        mini_size = 1024
        
        encodings = []
        
        # Ultra dense pixels (top-left)
        encoder1 = UltraDensePixelEncoder((mini_size, mini_size))
        img1 = encoder1.encode(video_data[:encoder1.capacity])
        encodings.append(('Ultra Dense', img1))
        
        # DNA-inspired (top-right)
        encoder2 = DNAInspiredEncoder(mini_size//2)
        img2 = encoder2.encode(video_data[:encoder2.capacity])
        encodings.append(('DNA Pattern', img2))
        
        # Spiral (bottom-left)
        encoder3 = SpiralDataMatrixEncoder(mini_size)
        img3 = encoder3.encode(video_data[:mini_size*mini_size*3])
        encodings.append(('Spiral', img3))
        
        # Spectral (bottom-right)
        encoder4 = SpectralEncoder(mini_size)
        img4 = encoder4.encode(video_data[:encoder4.capacity])
        encodings.append(('Spectral', img4))
        
        # Create poster
        poster_size = mini_size * 2 + 100
        poster = Image.new('RGB', (poster_size, poster_size), 'white')
        draw = ImageDraw.Draw(poster)
        
        # Add title
        draw.text((poster_size//2, 20), 
                 f"Movie: {self.video_path.name}", 
                 fill='black', anchor='mt')
        draw.text((poster_size//2, 40),
                 f"Size: {len(video_data):,} bytes",
                 fill='gray', anchor='mt')
        
        # Place encodings
        positions = [
            (50, 70),  # Top-left
            (50 + mini_size, 70),  # Top-right
            (50, 70 + mini_size),  # Bottom-left
            (50 + mini_size, 70 + mini_size)  # Bottom-right
        ]
        
        for (name, img), (x, y) in zip(encodings, positions):
            # Resize if needed
            if img.size != (mini_size, mini_size):
                img = img.resize((mini_size, mini_size), Image.Resampling.LANCZOS)
            
            poster.paste(img, (x, y))
            
            # Add label
            draw.text((x + mini_size//2, y - 5), name, fill='black', anchor='mb')
        
        # Save poster
        poster_path = self.output_dir / "hybrid_poster.png"
        poster.save(poster_path, dpi=(300, 300))
        print(f"Hybrid poster saved: {poster_path}")
        
        return poster
    
    def process(self, target_kb: int = 100):
        """
        Complete pipeline to encode movie into single image
        
        Args:
            target_kb: Target size in KB after compression
        """
        print(f"\n{'='*60}")
        print(f"SINGLE IMAGE MOVIE ENCODER")
        print(f"Input: {self.video_path}")
        print(f"Method: {self.method.value}")
        print(f"{'='*60}\n")
        
        # Step 1: Compress video
        video_data = self.compress_video_extreme(target_kb)
        
        # Step 2: Generate all formats
        results = self.generate_all_formats(video_data)
        
        # Step 3: Create hybrid poster
        self.create_hybrid_poster(video_data)
        
        # Print summary
        print(f"\n{'='*60}")
        print("ENCODING COMPLETE!")
        print(f"{'='*60}")
        
        print("\n📊 RESULTS SUMMARY:\n")
        for method, stats in results.items():
            print(f"{method.upper()}:")
            print(f"  Dimensions: {stats['dimensions']}")
            print(f"  Pixels: {stats['pixels']:,}")
            print(f"  PNG size: {stats['file_size']:,} bytes")
            print(f"  Compression: {stats['compression_ratio']:.2f}x")
            print()
        
        print("✅ All encodings complete!")
        print(f"📁 Output directory: {self.output_dir}")
        
        return results


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Encode entire movie into single image')
    parser.add_argument('video', help='Path to video file')
    parser.add_argument('--method', '-m', 
                       choices=['pixels', 'spectral', 'spiral', 'holographic', 'dna'],
                       default='pixels',
                       help='Encoding method')
    parser.add_argument('--size-kb', '-s', type=int, default=100,
                       help='Target compressed size in KB (default: 100)')
    
    args = parser.parse_args()
    
    # Check video exists
    if not Path(args.video).exists():
        print(f"Error: Video not found: {args.video}")
        sys.exit(1)
    
    # Map method
    method_map = {
        'pixels': EncodingMethod.ULTRA_DENSE_PIXELS,
        'spectral': EncodingMethod.SPECTRAL_ENCODING,
        'spiral': EncodingMethod.SPIRAL_DATAMATRIX,
        'holographic': EncodingMethod.HOLOGRAPHIC_STYLE,
        'dna': EncodingMethod.DNA_INSPIRED
    }
    
    # Process
    encoder = SingleImageMovieEncoder(
        video_path=args.video,
        method=method_map[args.method]
    )
    
    encoder.process(target_kb=args.size_kb)


if __name__ == "__main__":
    main()