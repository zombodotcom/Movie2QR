# 🚀 Quick Start Guide - Video2Code

## **Two Easy Ways to Run the System:**

### **Option 1: Console GUI (Recommended)**
```bash
python video2code_gui.py
```
- **Menu-driven interface**
- **Lists available video files automatically**
- **Cross-platform (Windows, Mac, Linux)**
- **User-friendly error handling**

### **Option 2: Windows Batch File**
```bash
.\run_video2code.bat
```
- **Double-click to run**
- **Windows only**
- **Simple prompts**

---

## **Step-by-Step Usage:**

### **1. Install Dependencies**
```bash
pip install -r requirements.txt
```

### **2. Create a Test Video (Optional)**
```bash
python create_test_video.py
```

### **3. Run the System**
```bash
python video2code_gui.py
```

### **4. Follow the Menu:**
1. **Option 4**: Create test video
2. **Option 2**: Encode video as custom color grid
3. **Option 3**: Decode video from poster
4. **Option 5**: Open output folder

---

## **What You Get:**

### **After Encoding:**
- ✅ **Printable poster** with all video data
- ✅ **Automatic decoder** script
- ✅ **Complete documentation**

### **After Decoding:**
- ✅ **Reconstructed video** file
- ✅ **Checksum verification** passed

---

## **Example Results:**

| Video Size | Format | Codes Needed | Poster Size |
|------------|--------|--------------|-------------|
| 316KB | Custom | 4 codes | 16.7" x 1.7" |
| 679KB | Custom | 7 codes | 16.7" x 1.7" |
| 1MB | Custom | 10 codes | 17" x 1.7" |

---

## **Troubleshooting:**

### **If you get Unicode errors:**
- The system is now fixed for Windows compatibility
- All emoji characters have been removed

### **If no video files found:**
- Run option 4 to create a test video first
- Or place your MP4 file in the same folder

### **If encoding fails:**
- Make sure your video file is valid MP4
- Check that all dependencies are installed

---

## **Advanced Usage:**

### **Command Line (for power users):**
```bash
# Analyze formats
python video2code.py your_video.mp4 --analyze

# Encode with custom format
python video2code.py your_video.mp4 --format custom

# Encode with QR codes
python video2code.py your_video.mp4 --format qr
```

---

**🎬 Your video encoding system is ready to use!** 📱✨ 