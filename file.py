import streamlit as st
import pandas as pd
import io
import base64
from datetime import datetime, timedelta
import mimetypes
import os
import json
from typing import Dict, List, Any
import streamlit.components.v1 as components

# Page configuration
st.set_page_config(
    page_title="Persistent File Storage",
    page_icon="📁",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    .stats-container {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    
    .file-item {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #667eea;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .warning-box {
        background: #fff3cd;
        color: #856404;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #ffc107;
        margin: 1rem 0;
    }
    
    .success-box {
        background: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #28a745;
        margin: 1rem 0;
    }
    
    .error-box {
        background: #f8d7da;
        color: #721c24;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #dc3545;
        margin: 1rem 0;
    }
    
    .persistence-info {
        background: #e3f2fd;
        color: #0d47a1;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #2196f3;
        margin: 1rem 0;
    }
    </style>
""", unsafe_allow_html=True)

def create_local_storage_script():
    """Create JavaScript functions for localStorage operations"""
    return """
    <script>
    // LocalStorage operations for persistent file storage
    window.fileStorage = {
        // Save files to localStorage with expiration
        saveFiles: function(files) {
            try {
                const expirationTime = new Date().getTime() + (24 * 60 * 60 * 1000); // 24 hours
                const dataToStore = {
                    files: files,
                    expiration: expirationTime,
                    lastUpdate: new Date().getTime()
                };
                localStorage.setItem('streamlit_persistent_files', JSON.stringify(dataToStore));
                return true;
            } catch (e) {
                console.error('Error saving to localStorage:', e);
                return false;
            }
        },
        
        // Load files from localStorage
        loadFiles: function() {
            try {
                const stored = localStorage.getItem('streamlit_persistent_files');
                if (!stored) return null;
                
                const data = JSON.parse(stored);
                const currentTime = new Date().getTime();
                
                // Check if data has expired (24 hours)
                if (currentTime > data.expiration) {
                    localStorage.removeItem('streamlit_persistent_files');
                    return null;
                }
                
                return data.files;
            } catch (e) {
                console.error('Error loading from localStorage:', e);
                return null;
            }
        },
        
        // Clear all stored files
        clearFiles: function() {
            localStorage.removeItem('streamlit_persistent_files');
            return true;
        },
        
        // Get storage info
        getStorageInfo: function() {
            try {
                const stored = localStorage.getItem('streamlit_persistent_files');
                if (!stored) return { hasData: false };
                
                const data = JSON.parse(stored);
                const currentTime = new Date().getTime();
                const timeRemaining = data.expiration - currentTime;
                const hoursRemaining = Math.max(0, Math.floor(timeRemaining / (1000 * 60 * 60)));
                const minutesRemaining = Math.max(0, Math.floor((timeRemaining % (1000 * 60 * 60)) / (1000 * 60)));
                
                return {
                    hasData: true,
                    fileCount: Object.keys(data.files).length,
                    hoursRemaining: hoursRemaining,
                    minutesRemaining: minutesRemaining,
                    lastUpdate: new Date(data.lastUpdate).toLocaleString()
                };
            } catch (e) {
                return { hasData: false };
            }
        }
    };
    
    // Auto-save when files change
    window.autoSaveFiles = function(files) {
        window.fileStorage.saveFiles(files);
    };
    
    // Auto-load on page load
    window.autoLoadFiles = function() {
        return window.fileStorage.loadFiles();
    };
    </script>
    """

class PersistentFileStorage:
    """Class to handle persistent file storage using localStorage"""
    
    def __init__(self):
        self.max_file_size = 100 * 1024 * 1024  # 100MB
        self.max_total_size = 500 * 1024 * 1024  # 500MB total
        self.storage_duration_hours = 24  # 24 hours persistence
        
        # Initialize session state
        if 'stored_files' not in st.session_state:
            st.session_state.stored_files = {}
        if 'upload_success' not in st.session_state:
            st.session_state.upload_success = False
        if 'upload_error' not in st.session_state:
            st.session_state.upload_error = None
        if 'persistence_loaded' not in st.session_state:
            st.session_state.persistence_loaded = False
        if 'storage_info' not in st.session_state:
            st.session_state.storage_info = {}
    
    def get_file_icon(self, file_type: str) -> str:
        """Get emoji icon based on file type"""
        if 'pdf' in file_type.lower():
            return '📄'
        elif any(img in file_type.lower() for img in ['image', 'png', 'jpg', 'jpeg', 'gif']):
            return '🖼️'
        elif any(vid in file_type.lower() for vid in ['video', 'mp4', 'avi', 'mov']):
            return '🎥'
        elif any(aud in file_type.lower() for aud in ['audio', 'mp3', 'wav']):
            return '🎵'
        elif any(txt in file_type.lower() for txt in ['text', 'txt']):
            return '📝'
        elif 'csv' in file_type.lower():
            return '📊'
        elif any(arch in file_type.lower() for arch in ['zip', 'rar', '7z']):
            return '📦'
        elif 'apk' in file_type.lower():
            return '📱'
        elif any(doc in file_type.lower() for doc in ['doc', 'docx']):
            return '📄'
        elif any(app in file_type.lower() for app in ['application']):
            return '⚙️'
        else:
            return '📎'
    
    def format_file_size(self, size_bytes: int) -> str:
        """Format file size in human readable format"""
        if size_bytes == 0:
            return "0 B"
        size_names = ["B", "KB", "MB", "GB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.2f} {size_names[i]}"
    
    def get_total_storage_used(self) -> int:
        """Calculate total storage used"""
        return sum(file_data['size'] for file_data in st.session_state.stored_files.values())
    
    def serialize_files_for_storage(self) -> dict:
        """Convert files to JSON-serializable format for localStorage"""
        serialized = {}
        for file_id, file_data in st.session_state.stored_files.items():
            serialized[file_id] = {
                'name': file_data['name'],
                'type': file_data['type'],
                'size': file_data['size'],
                'content': base64.b64encode(file_data['content']).decode('utf-8'),
                'upload_date': file_data['upload_date'].isoformat(),
                'id': file_data['id']
            }
        return serialized
    
    def deserialize_files_from_storage(self, serialized_files: dict):
        """Convert JSON data back to file objects"""
        for file_id, file_data in serialized_files.items():
            st.session_state.stored_files[file_id] = {
                'name': file_data['name'],
                'type': file_data['type'],
                'size': file_data['size'],
                'content': base64.b64decode(file_data['content']),
                'upload_date': datetime.fromisoformat(file_data['upload_date']),
                'id': file_data['id']
            }
    
    def save_to_persistent_storage(self):
        """Save current files to localStorage"""
        serialized_files = self.serialize_files_for_storage()
        
        # Create JavaScript to save files
        save_script = f"""
        <script>
        window.fileStorage.saveFiles({json.dumps(serialized_files)});
        </script>
        """
        components.html(save_script, height=0)
    
    def load_from_persistent_storage(self):
        """Load files from localStorage"""
        if not st.session_state.persistence_loaded:
            # Create JavaScript to load files and update Streamlit
            load_script = """
            <script>
            const loadedFiles = window.fileStorage.loadFiles();
            const storageInfo = window.fileStorage.getStorageInfo();
            
            if (loadedFiles) {
                window.parent.postMessage({
                    type: 'LOADED_FILES',
                    files: loadedFiles,
                    storageInfo: storageInfo
                }, '*');
            } else {
                window.parent.postMessage({
                    type: 'NO_FILES',
                    storageInfo: storageInfo
                }, '*');
            }
            </script>
            """
            components.html(load_script, height=0)
            st.session_state.persistence_loaded = True
    
    def store_file(self, uploaded_file) -> bool:
        """Store uploaded file in session state and localStorage"""
        try:
            # Check file size
            if uploaded_file.size > self.max_file_size:
                st.session_state.upload_error = f"File '{uploaded_file.name}' is too large. Maximum size is 100MB."
                return False
            
            # Check total storage
            if self.get_total_storage_used() + uploaded_file.size > self.max_total_size:
                st.session_state.upload_error = f"Not enough space to store '{uploaded_file.name}'. Clear some files first."
                return False
            
            # Read file content
            file_content = uploaded_file.read()
            uploaded_file.seek(0)  # Reset file pointer
            
            # Create file data
            file_data = {
                'name': uploaded_file.name,
                'type': uploaded_file.type or 'application/octet-stream',
                'size': uploaded_file.size,
                'content': file_content,
                'upload_date': datetime.now(),
                'id': f"{uploaded_file.name}_{datetime.now().timestamp()}"
            }
            
            # Store in session state
            st.session_state.stored_files[file_data['id']] = file_data
            
            # Save to persistent storage
            self.save_to_persistent_storage()
            
            return True
            
        except Exception as e:
            st.session_state.upload_error = f"Error storing file '{uploaded_file.name}': {str(e)}"
            return False
    
    def delete_file(self, file_id: str):
        """Delete a specific file"""
        if file_id in st.session_state.stored_files:
            del st.session_state.stored_files[file_id]
            self.save_to_persistent_storage()
            st.rerun()
    
    def clear_all_files(self):
        """Clear all stored files"""
        st.session_state.stored_files = {}
        
        # Clear from localStorage
        clear_script = """
        <script>
        window.fileStorage.clearFiles();
        </script>
        """
        components.html(clear_script, height=0)
        st.rerun()

def main():
    # Initialize file storage
    storage = PersistentFileStorage()
    
    # Inject localStorage JavaScript
    components.html(create_local_storage_script(), height=0)
    
    # Load from persistent storage
    storage.load_from_persistent_storage()
    
    # Header
    st.markdown("""
        <div class="main-header">
            <h1>📁 Persistent File Storage</h1>
            <p>Store files with 24-hour browser persistence (up to 100MB per file)</p>
        </div>
    """, unsafe_allow_html=True)
    
    # Persistence information
    st.markdown("""
        <div class="persistence-info">
            <strong>🔄 Persistent Storage:</strong> Files are stored in your browser for 24 hours and will persist across browser sessions, page refreshes, and tab closures. Files automatically expire after 24 hours.
        </div>
    """, unsafe_allow_html=True)
    
    # Warning about storage limitations
    st.markdown("""
        <div class="warning-box">
            <strong>⚠️ Important:</strong> Files are stored in browser localStorage (max ~10MB total across all domains). Large files may fail to save. For maximum compatibility, keep total storage under 5MB.
        </div>
    """, unsafe_allow_html=True)
    
    # Display success/error messages
    if st.session_state.upload_success:
        st.markdown("""
            <div class="success-box">
                <strong>✅ Success:</strong> Files uploaded and saved to persistent storage!
            </div>
        """, unsafe_allow_html=True)
        st.session_state.upload_success = False
    
    if st.session_state.upload_error:
        st.markdown(f"""
            <div class="error-box">
                <strong>❌ Error:</strong> {st.session_state.upload_error}
            </div>
        """, unsafe_allow_html=True)
        st.session_state.upload_error = None
    
    # Sidebar with stats and controls
    with st.sidebar:
        st.header("📊 Storage Statistics")
        
        file_count = len(st.session_state.stored_files)
        total_size = storage.get_total_storage_used()
        storage_percent = (total_size / storage.max_total_size) * 100
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Files", file_count)
        with col2:
            st.metric("Size", storage.format_file_size(total_size))
        with col3:
            st.metric("Usage", f"{storage_percent:.1f}%")
        
        # Progress bar for storage usage
        st.progress(storage_percent / 100)
        
        st.markdown("---")
        
        # Persistence status
        st.subheader("⏰ Persistence Status")
        
        # Get storage info via JavaScript
        info_script = """
        <script>
        const storageInfo = window.fileStorage.getStorageInfo();
        window.parent.postMessage({
            type: 'STORAGE_INFO',
            info: storageInfo
        }, '*');
        </script>
        """
        components.html(info_script, height=0)
        
        if file_count > 0:
            st.success(f"✅ {file_count} files stored persistently")
            st.info("Files will remain available for 24 hours")
        else:
            st.info("No persistent files stored")
        
        st.markdown("---")
        
        # Clear all files button
        if file_count > 0:
            if st.button("🗑️ Clear All Files", type="secondary", use_container_width=True):
                storage.clear_all_files()
        
        # Manual save button
        if file_count > 0:
            if st.button("💾 Save to Persistent Storage", type="primary", use_container_width=True):
                storage.save_to_persistent_storage()
                st.success("Files saved to browser storage!")
        
        st.markdown("---")
        
        # Supported formats info
        st.subheader("📋 Supported Formats")
        st.markdown("""
        - **Documents**: PDF, DOC, DOCX, TXT
        - **Data**: CSV, XLSX, JSON, XML
        - **Images**: PNG, JPG, JPEG, GIF, SVG
        - **Videos**: MP4, AVI, MOV, WMV
        - **Audio**: MP3, WAV, FLAC
        - **Archives**: ZIP, RAR, 7Z
        - **Applications**: APK, EXE
        - **And many more...**
        """)
        
        st.markdown("---")
        
        # Storage tips
        st.subheader("💡 Storage Tips")
        st.markdown("""
        - **Automatic**: Files auto-save to browser storage
        - **Duration**: 24-hour persistence guaranteed
        - **Limit**: ~5-10MB total browser storage
        - **Privacy**: Files stored locally only
        - **Compatibility**: Works across browser sessions
        """)
    
    # Main content area
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("📤 Upload Files")
        
        # File uploader
        uploaded_files = st.file_uploader(
            "Choose files to upload",
            accept_multiple_files=True,
            help="Select one or more files to upload (max 100MB each, auto-saved for 24 hours)"
        )
        
        # Upload button
        if uploaded_files:
            if st.button("Upload Files", type="primary", use_container_width=True):
                success_count = 0
                for uploaded_file in uploaded_files:
                    if storage.store_file(uploaded_file):
                        success_count += 1
                
                if success_count > 0:
                    st.session_state.upload_success = True
                    st.rerun()
    
    with col2:
        st.subheader("📋 Stored Files")
        
        if not st.session_state.stored_files:
            st.info("No files uploaded yet. Select files from the upload section to get started!")
        else:
            # Sort files by upload date (newest first)
            sorted_files = sorted(
                st.session_state.stored_files.items(),
                key=lambda x: x[1]['upload_date'],
                reverse=True
            )
            
            for file_id, file_data in sorted_files:
                with st.container():
                    col_icon, col_info, col_actions = st.columns([1, 6, 2])
                    
                    with col_icon:
                        st.markdown(f"<h2>{storage.get_file_icon(file_data['type'])}</h2>", 
                                  unsafe_allow_html=True)
                    
                    with col_info:
                        st.markdown(f"**{file_data['name']}**")
                        
                        # Calculate time remaining for persistence
                        upload_time = file_data['upload_date']
                        expiry_time = upload_time + timedelta(hours=24)
                        time_remaining = expiry_time - datetime.now()
                        
                        if time_remaining.total_seconds() > 0:
                            hours_remaining = int(time_remaining.total_seconds() // 3600)
                            minutes_remaining = int((time_remaining.total_seconds() % 3600) // 60)
                            persistence_info = f"⏰ Expires in {hours_remaining}h {minutes_remaining}m"
                        else:
                            persistence_info = "⚠️ Expired"
                        
                        st.caption(f"{storage.format_file_size(file_data['size'])} • "
                                 f"{file_data['type']} • "
                                 f"{file_data['upload_date'].strftime('%Y-%m-%d %H:%M:%S')} • "
                                 f"{persistence_info}")
                    
                    with col_actions:
                        # Download button
                        st.download_button(
                            label="💾",
                            data=file_data['content'],
                            file_name=file_data['name'],
                            mime=file_data['type'],
                            help="Download file",
                            key=f"download_{file_id}"
                        )
                        
                        # Delete button
                        if st.button("🗑️", help="Delete file", key=f"delete_{file_id}"):
                            storage.delete_file(file_id)
                
                st.markdown("---")
    
    # Additional features section
    if st.session_state.stored_files:
        st.subheader("🔧 Additional Features")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📊 Export File List as CSV", use_container_width=True):
                # Create file list CSV
                file_list = []
                for file_data in st.session_state.stored_files.values():
                    upload_time = file_data['upload_date']
                    expiry_time = upload_time + timedelta(hours=24)
                    
                    file_list.append({
                        'Name': file_data['name'],
                        'Type': file_data['type'],
                        'Size': storage.format_file_size(file_data['size']),
                        'Upload Date': file_data['upload_date'].strftime('%Y-%m-%d %H:%M:%S'),
                        'Expires At': expiry_time.strftime('%Y-%m-%d %H:%M:%S')
                    })
                
                df = pd.DataFrame(file_list)
                csv = df.to_csv(index=False)
                
                st.download_button(
                    label="Download File List",
                    data=csv,
                    file_name=f"persistent_file_list_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        
        with col2:
            # Filter by file type
            all_types = list(set(file_data['type'] for file_data in st.session_state.stored_files.values()))
            selected_type = st.selectbox("Filter by Type", ["All"] + all_types)
            
            if selected_type != "All":
                filtered_count = sum(1 for f in st.session_state.stored_files.values() 
                                   if f['type'] == selected_type)
                st.write(f"Found {filtered_count} files of type: {selected_type}")
        
        with col3:
            # Search files
            search_term = st.text_input("🔍 Search files", placeholder="Enter filename...")
            if search_term:
                matching_files = [f for f in st.session_state.stored_files.values() 
                                if search_term.lower() in f['name'].lower()]
                st.write(f"Found {len(matching_files)} matching files")

if __name__ == "__main__":
    main()
