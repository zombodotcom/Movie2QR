#!/usr/bin/env python3
"""
Advanced Video to Barcode Encoder
Supports multiple encoding formats including a custom high-density color grid solution
"""

import os
import sys
import math
import json
import base64
import hashlib
import struct
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import argparse
from enum import Enum

try:
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
except ImportError:
    print("Please install required packages: pip install Pillow numpy")
    sys.exit(1)

# Optional imports for different barcode formats
try:
    import qrcode
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

try:
    from pyzbar import pyzbar
    HAS_DECODER = True
except ImportError:
    HAS_DECODER = False


class BarcodeFormat(Enum):
    """Supported barcode formats with their characteristics"""
    QR_CODE = ("qr", 2953, 2)  # name, max_bytes, colors
    AZTEC = ("aztec", 3832, 2)
    DATA_MATRIX = ("datamatrix", 3116, 2)
    PDF417 = ("pdf417", 2710, 2)
    CUSTOM_COLOR = ("custom", 100000, 256)  # Our custom format
    CUSTOM_HYBRID = ("hybrid", 50000, 64)  # Balanced custom format


class CustomColorGrid:
    """
    Custom high-density color grid encoder
    Uses color channels to encode data much more efficiently than traditional barcodes
    """
    
    def __init__(self, 
                 data_capacity: int = 100000,
                 grid_size: int = 800,
                 color_bits: int = 8,
                 error_correction: float = 0.1):
        """
        Initialize custom encoder
        
        Args:
            data_capacity: Target bytes per code
            grid_size: Pixel dimension of the code
            color_bits: Bits per color channel (8 = 256 colors)
            error_correction: Fraction for error correction
        """
        self.data_capacity = data_capacity
        self.grid_size = grid_size
        self.color_bits = color_bits
        self.error_correction = error_correction
        
        # Calculate grid parameters
        self.colors = 2 ** color_bits
        self.pixel_size = 4  # Size of each data pixel
        self.grid_cells = grid_size // self.pixel_size
        self.header_size = 64  # Bytes for metadata
        
        # Calculate actual capacity
        total_pixels = self.grid_cells * self.grid_cells
        # 3 channels (RGB), each encoding color_bits
        bits_per_pixel = 3 * color_bits
        total_bits = total_pixels * bits_per_pixel
        self.actual_capacity = (total_bits // 8) - self.header_size
        
    def encode(self, data: bytes, index: int, total: int) -> Image.Image:
        """
        Encode data into custom color grid
        
        Args:
            data: Data to encode
            index: Index of this chunk
            total: Total number of chunks
            
        Returns:
            PIL Image of the encoded grid
        """
        # Create image
        img = Image.new('RGB', (self.grid_size, self.grid_size), 'white')
        pixels = img.load()
        
        # Prepare data with header
        header = struct.pack('>IIII', 
                           0xDEADBEEF,  # Magic number
                           index,
                           total,
                           len(data))
        
        # Add checksum
        checksum = hashlib.sha256(data).digest()[:16]
        full_data = header + checksum + data
        
        # Pad data to fill grid
        max_size = self.actual_capacity
        if len(full_data) < max_size:
            full_data += b'\x00' * (max_size - len(full_data))
        
        # Encode data into pixels
        data_idx = 0
        for y in range(0, self.grid_size, self.pixel_size):
            for x in range(0, self.grid_size, self.pixel_size):
                if data_idx + 2 < len(full_data):
                    # Get 3 bytes for RGB
                    r = full_data[data_idx] if data_idx < len(full_data) else 0
                    g = full_data[data_idx + 1] if data_idx + 1 < len(full_data) else 0
                    b = full_data[data_idx + 2] if data_idx + 2 < len(full_data) else 0
                    
                    # Fill pixel block
                    for dy in range(self.pixel_size):
                        for dx in range(self.pixel_size):
                            if y + dy < self.grid_size and x + dx < self.grid_size:
                                pixels[x + dx, y + dy] = (r, g, b)
                    
                    data_idx += 3
        
        # Add alignment markers (corners)
        marker_size = 20
        # Top-left: Black
        for y in range(marker_size):
            for x in range(marker_size):
                pixels[x, y] = (0, 0, 0)
        
        # Top-right: Red
        for y in range(marker_size):
            for x in range(self.grid_size - marker_size, self.grid_size):
                pixels[x, y] = (255, 0, 0)
        
        # Bottom-left: Green
        for y in range(self.grid_size - marker_size, self.grid_size):
            for x in range(marker_size):
                pixels[x, y] = (0, 255, 0)
        
        # Bottom-right: Blue
        for y in range(self.grid_size - marker_size, self.grid_size):
            for x in range(self.grid_size - marker_size, self.grid_size):
                pixels[x, y] = (0, 0, 255)
        
        return img
    
    def decode(self, img: Image.Image) -> Optional[bytes]:
        """
        Decode data from custom color grid
        
        Args:
            img: PIL Image to decode
            
        Returns:
            Decoded data or None if failed
        """
        # Resize if needed
        if img.size != (self.grid_size, self.grid_size):
            img = img.resize((self.grid_size, self.grid_size), Image.Resampling.NEAREST)
        
        pixels = img.load()
        data = bytearray()
        
        # Decode pixels
        for y in range(0, self.grid_size, self.pixel_size):
            for x in range(0, self.grid_size, self.pixel_size):
                # Sample center of pixel block
                cx = x + self.pixel_size // 2
                cy = y + self.pixel_size // 2
                
                if cx < self.grid_size and cy < self.grid_size:
                    r, g, b = pixels[cx, cy][:3]  # Handle RGBA
                    data.extend([r, g, b])
        
        # Extract header
        if len(data) < self.header_size:
            return None
        
        magic, index, total, size = struct.unpack('>IIII', bytes(data[:16]))
        if magic != 0xDEADBEEF:
            return None
        
        # Extract checksum and data
        checksum = bytes(data[16:32])
        actual_data = bytes(data[32:32 + size])
        
        # Verify checksum
        if hashlib.sha256(actual_data).digest()[:16] != checksum:
            print("Checksum mismatch!")
            return None
        
        return actual_data


class VideoToBarcodeEncoder:
    """Universal video to barcode encoder supporting multiple formats"""
    
    def __init__(self,
                 video_path: str,
                 output_dir: str = "barcode_output",
                 format_type: BarcodeFormat = BarcodeFormat.CUSTOM_COLOR):
        """
        Initialize encoder
        
        Args:
            video_path: Path to video file
            output_dir: Output directory
            format_type: Barcode format to use
        """
        self.video_path = Path(video_path)
        self.output_dir = Path(output_dir)
        self.format = format_type
        
        # Create directories
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.chunks_dir = self.output_dir / "chunks"
        self.codes_dir = self.output_dir / "codes"
        self.chunks_dir.mkdir(exist_ok=True)
        self.codes_dir.mkdir(exist_ok=True)
        
        # Set format-specific parameters
        _, self.chunk_size, self.colors = format_type.value
        
        # Initialize custom encoder if needed
        if format_type in [BarcodeFormat.CUSTOM_COLOR, BarcodeFormat.CUSTOM_HYBRID]:
            self.custom_encoder = CustomColorGrid(
                data_capacity=self.chunk_size,
                color_bits=int(math.log2(self.colors))
            )
    
    def analyze_formats(self) -> Dict:
        """
        Analyze and compare different barcode formats for the video
        
        Returns:
            Comparison of formats
        """
        file_size = self.video_path.stat().st_size
        results = {}
        
        print(f"\n{'='*60}")
        print(f"FORMAT COMPARISON for {file_size:,} bytes")
        print(f"{'='*60}\n")
        
        for format_type in BarcodeFormat:
            name, capacity, colors = format_type.value
            
            num_codes = math.ceil(file_size / capacity)
            
            # Estimate poster size
            codes_per_row = 10
            code_size = 500  # pixels
            num_rows = math.ceil(num_codes / codes_per_row)
            poster_width = codes_per_row * code_size
            poster_height = num_rows * code_size
            
            results[name] = {
                'capacity_per_code': capacity,
                'num_codes': num_codes,
                'colors': colors,
                'poster_size': f"{poster_width}x{poster_height}px",
                'poster_inches': f"{poster_width/300:.1f}x{poster_height/300:.1f}\" at 300dpi",
                'efficiency': capacity / (code_size * code_size) * 100
            }
            
            print(f"{name.upper()}:")
            print(f"  Capacity: {capacity:,} bytes/code")
            print(f"  Colors: {colors}")
            print(f"  Codes needed: {num_codes}")
            print(f"  Poster size: {results[name]['poster_inches']}")
            print(f"  Efficiency: {results[name]['efficiency']:.2f}%")
            print()
        
        # Recommendation
        print(f"{'='*60}")
        print("RECOMMENDATION:")
        if file_size < 100000:  # < 100KB
            print("QR codes are sufficient for this small file")
        elif file_size < 1000000:  # < 1MB
            print("PDF417 or Aztec codes would work well")
        elif file_size < 10000000:  # < 10MB
            print("Custom Color Grid is recommended for efficiency")
        else:
            print("Custom Color Grid with compression is necessary")
        print(f"{'='*60}\n")
        
        return results
    
    def encode_qr(self, data: bytes, index: int) -> Image.Image:
        """Encode data as QR code"""
        if not HAS_QRCODE:
            print("Install qrcode: pip install qrcode[pil]")
            return self._create_placeholder(index)
        
        qr = qrcode.QRCode(
            version=40,  # Maximum version
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(data)
        qr.make(fit=True)
        return qr.make_image(fill_color="black", back_color="white")
    
    def encode_aztec(self, data: bytes, index: int) -> Image.Image:
        """Encode data as Aztec code (placeholder)"""
        # Would need pylibdmtx or other library
        return self._create_aztec_placeholder(data, index)
    
    def _create_aztec_placeholder(self, data: bytes, index: int) -> Image.Image:
        """Create Aztec-style placeholder"""
        size = 500
        img = Image.new('RGB', (size, size), 'white')
        draw = ImageDraw.Draw(img)
        
        # Draw concentric squares (Aztec pyramid style)
        center = size // 2
        max_rings = 20
        for i in range(max_rings):
            box_size = size - (i * 25)
            if box_size > 0:
                color = 'black' if i % 2 == 0 else 'white'
                x0 = center - box_size // 2
                y0 = center - box_size // 2
                x1 = center + box_size // 2
                y1 = center + box_size // 2
                draw.rectangle([x0, y0, x1, y1], fill=color)
        
        # Add center bullseye
        draw.ellipse([center-30, center-30, center+30, center+30], fill='black')
        draw.ellipse([center-20, center-20, center+20, center+20], fill='white')
        draw.ellipse([center-10, center-10, center+10, center+10], fill='black')
        
        # Add index
        draw.text((center, size-20), f"Aztec #{index}", fill='black', anchor='mt')
        
        return img
    
    def _create_placeholder(self, index: int) -> Image.Image:
        """Create generic placeholder"""
        size = 500
        img = Image.new('RGB', (size, size), 'white')
        draw = ImageDraw.Draw(img)
        draw.rectangle([10, 10, size-10, size-10], outline='black', width=2)
        draw.text((size//2, size//2), f"Code #{index}", fill='black', anchor='mm')
        return img
    
    def chunk_file(self) -> List[Dict]:
        """Split file into chunks"""
        chunks = []
        file_size = self.video_path.stat().st_size
        num_chunks = math.ceil(file_size / self.chunk_size)
        
        print(f"Chunking {file_size:,} bytes into {num_chunks} chunks...")
        
        with open(self.video_path, 'rb') as f:
            for i in range(num_chunks):
                chunk_data = f.read(self.chunk_size)
                
                # Save chunk
                chunk_path = self.chunks_dir / f"chunk_{i:04d}.bin"
                chunk_path.write_bytes(chunk_data)
                
                chunks.append({
                    'index': i,
                    'path': str(chunk_path),
                    'size': len(chunk_data),
                    'total': num_chunks
                })
        
        return chunks
    
    def generate_codes(self, chunks: List[Dict]) -> List[Path]:
        """Generate barcode images for all chunks"""
        print(f"Generating {len(chunks)} {self.format.value[0]} codes...")
        code_paths = []
        
        for chunk_info in chunks:
            # Read chunk data
            chunk_data = Path(chunk_info['path']).read_bytes()
            
            # Generate appropriate code
            if self.format == BarcodeFormat.QR_CODE:
                img = self.encode_qr(chunk_data, chunk_info['index'])
            elif self.format == BarcodeFormat.AZTEC:
                img = self.encode_aztec(chunk_data, chunk_info['index'])
            elif self.format in [BarcodeFormat.CUSTOM_COLOR, BarcodeFormat.CUSTOM_HYBRID]:
                img = self.custom_encoder.encode(
                    chunk_data, 
                    chunk_info['index'],
                    chunk_info['total']
                )
            else:
                img = self._create_placeholder(chunk_info['index'])
            
            # Save code
            code_path = self.codes_dir / f"code_{chunk_info['index']:04d}.png"
            img.save(code_path)
            code_paths.append(code_path)
            
            if (chunk_info['index'] + 1) % 10 == 0:
                print(f"  Generated {chunk_info['index']+1}/{len(chunks)}")
        
        return code_paths
    
    def create_poster(self, code_paths: List[Path], codes_per_row: int = 10) -> Path:
        """Create poster with all codes"""
        num_codes = len(code_paths)
        num_rows = math.ceil(num_codes / codes_per_row)
        
        # Get code size
        first_code = Image.open(code_paths[0])
        code_size = first_code.size[0]
        
        # Calculate poster size
        margin = 50
        spacing = 20
        poster_width = margin * 2 + codes_per_row * code_size + (codes_per_row - 1) * spacing
        poster_height = margin * 2 + num_rows * code_size + (num_rows - 1) * spacing + 200
        
        print(f"Creating poster: {poster_width}x{poster_height}px")
        
        poster = Image.new('RGB', (poster_width, poster_height), 'white')
        draw = ImageDraw.Draw(poster)
        
        # Title
        format_name = self.format.value[0].upper()
        draw.text((poster_width//2, 30), 
                 f"{format_name} Video Storage System", 
                 fill='black', anchor='mt')
        
        # Stats
        stats = [
            f"Format: {format_name}",
            f"Video: {self.video_path.name}",
            f"Size: {self.video_path.stat().st_size:,} bytes",
            f"Codes: {num_codes}",
            f"Capacity/code: {self.chunk_size:,} bytes"
        ]
        
        y = 70
        for stat in stats:
            draw.text((poster_width//2, y), stat, fill='gray', anchor='mt')
            y += 25
        
        # Place codes
        start_y = 200
        for i, code_path in enumerate(code_paths):
            row = i // codes_per_row
            col = i % codes_per_row
            
            x = margin + col * (code_size + spacing)
            y = start_y + row * (code_size + spacing)
            
            code_img = Image.open(code_path)
            poster.paste(code_img, (x, y))
            
            # Add index
            draw.text((x + code_size//2, y + code_size + 5),
                     f"{i+1}/{num_codes}", fill='black', anchor='mt')
        
        # Save
        poster_path = self.output_dir / f"poster_{format_name}.png"
        poster.save(poster_path, dpi=(300, 300))
        print(f"Poster saved: {poster_path}")
        
        return poster_path
    
    def generate_decoder(self) -> Path:
        """Generate decoder script"""
        decoder = f'''#!/usr/bin/env python3
"""
Decoder for {self.format.value[0]} video storage
"""

import json
from pathlib import Path

def decode_{self.format.value[0]}(codes_dir, output_path):
    """Decode and reconstruct video"""
    
    # Read metadata
    metadata_path = Path(codes_dir).parent / "metadata.json"
    with open(metadata_path) as f:
        metadata = json.load(f)
    
    print(f"Reconstructing {{metadata['num_chunks']}} chunks...")
    
    # Custom decoder would go here
    # For now, just combine chunks
    chunks_dir = Path(codes_dir).parent / "chunks"
    with open(output_path, 'wb') as out:
        for i in range(metadata['num_chunks']):
            chunk_path = chunks_dir / f"chunk_{{i:04d}}.bin"
            if chunk_path.exists():
                out.write(chunk_path.read_bytes())
    
    print(f"Reconstructed: {{output_path}}")

if __name__ == "__main__":
    decode_{self.format.value[0]}("codes", "reconstructed.mp4")
'''
        
        decoder_path = self.output_dir / "decoder.py"
        decoder_path.write_text(decoder)
        return decoder_path
    
    def process(self) -> Dict:
        """Run complete pipeline"""
        print(f"\nProcessing with {self.format.value[0]} format...")
        
        # Analyze formats first
        self.analyze_formats()
        
        # Chunk file
        chunks = self.chunk_file()
        
        # Generate codes
        code_paths = self.generate_codes(chunks)
        
        # Create poster
        poster_path = self.create_poster(code_paths)
        
        # Generate decoder
        decoder_path = self.generate_decoder()
        
        # Save metadata
        metadata = {
            'format': self.format.value[0],
            'video': self.video_path.name,
            'size': self.video_path.stat().st_size,
            'chunk_size': self.chunk_size,
            'num_chunks': len(chunks),
            'chunks': chunks
        }
        
        metadata_path = self.output_dir / "metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return {
            'format': self.format.value[0],
            'num_codes': len(code_paths),
            'poster': str(poster_path),
            'decoder': str(decoder_path)
        }


def main():
    parser = argparse.ArgumentParser(description='Encode video into barcodes')
    parser.add_argument('video', help='Video file path')
    parser.add_argument('--format', '-f', 
                       choices=['qr', 'aztec', 'custom', 'hybrid'],
                       default='custom',
                       help='Barcode format (default: custom)')
    parser.add_argument('--analyze', '-a', action='store_true',
                       help='Analyze and compare formats')
    parser.add_argument('--output', '-o', default='barcode_output',
                       help='Output directory')
    
    args = parser.parse_args()
    
    # Map format choice
    format_map = {
        'qr': BarcodeFormat.QR_CODE,
        'aztec': BarcodeFormat.AZTEC,
        'custom': BarcodeFormat.CUSTOM_COLOR,
        'hybrid': BarcodeFormat.CUSTOM_HYBRID
    }
    
    # Create encoder
    encoder = VideoToBarcodeEncoder(
        video_path=args.video,
        output_dir=args.output,
        format_type=format_map[args.format]
    )
    
    # Process
    if args.analyze:
        encoder.analyze_formats()
    else:
        results = encoder.process()
        print(f"\nCreated {results['num_codes']} {results['format']} codes")
        print(f"Poster: {results['poster']}")


if __name__ == "__main__":
    main()
