// src/App.js
import React, { useState } from 'react';
import axios from 'axios';
import TextTTPPage from './pages/TextTTPPage';
import { API_BASE_URL } from './config/api';

function App() {
  const [activeTab, setActiveTab] = useState('upload');
  const [files, setFiles] = useState([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [message, setMessage] = useState("");

  const handleFileChange = (e) => {
    setFiles(e.target.files);
    setMessage(""); // Clear previous message
  };

  const handleDownloadSigma = async () => {
    if (files.length === 0) {
      setMessage("Please select files to process.");
      return;
    }

    setIsProcessing(true);
    setMessage("");

    // Process files one by one
    for (let singleFile of files) {
      await processFile(singleFile);
    }

    setIsProcessing(false);
  };

  const processFile = async (singleFile) => {
    const formData = new FormData();
    formData.append("file", singleFile);

    console.log(`🔄 Starting processing for file: ${singleFile.name}`);
    setMessage(`Processing ${singleFile.name}...`);

    try {
      const response = await axios.post(`${API_BASE_URL}/upload/`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
        responseType: 'blob', // Important for file download
        timeout: 600000, // 10 minutes timeout for processing
      });

      // Create download
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `sigma_rules_${singleFile.name.replace('.zip', '').replace('.pptx', '')}.zip`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      
      console.log(`📥 Downloaded ZIP file for: ${singleFile.name}`);
      setMessage(`✅ Completed processing ${singleFile.name}`);

    } catch (err) {
      console.error(`❌ Error processing file ${singleFile.name}:`, err);
      if (err.response && err.response.data) {
        // If the response is JSON error
        try {
          const errorText = await err.response.data.text();
          const errorData = JSON.parse(errorText);
          setMessage(`Error processing ${singleFile.name}: ${errorData.message}`);
        } catch {
          setMessage(`Error processing ${singleFile.name}: ${err.message}`);
        }
      } else {
        setMessage(`Error processing ${singleFile.name}: ${err.message}`);
      }
    }
  };

  return (
    <div>
      {/* Navigation Tabs */}
      <nav className="navbar navbar-expand-lg navbar-light bg-light">
        <div className="container">
          <span className="navbar-brand">Sigma Generator</span>
          <ul className="navbar-nav">
            <li className="nav-item">
              <button
                className={`nav-link btn btn-link ${activeTab === 'upload' ? 'active' : ''}`}
                onClick={() => setActiveTab('upload')}
              >
                File Upload
              </button>
            </li>
            <li className="nav-item">
              <button
                className={`nav-link btn btn-link ${activeTab === 'text-ttp' ? 'active' : ''}`}
                onClick={() => setActiveTab('text-ttp')}
              >
                Text TTP
              </button>
            </li>
          </ul>
        </div>
      </nav>

      {/* Content */}
      {activeTab === 'upload' ? (
        <UploadPage 
          files={files}
          isProcessing={isProcessing}
          message={message}
          handleFileChange={handleFileChange}
          handleDownloadSigma={handleDownloadSigma}
        />
      ) : (
        <TextTTPPage />
      )}
    </div>
  );
}

function UploadPage({ files, isProcessing, message, handleFileChange, handleDownloadSigma }) {
  return (
    <div className="container mt-5">
      <h2 className="mb-4">Download Sigma Rules</h2>
      <div className="card">
        <div className="card-header">
          <h5 className="card-title mb-0">Select .PPTX or .ZIP files to generate Sigma rules</h5>
        </div>
        <div className="card-body">
          <div className="row align-items-center">
            <div className="col-md-8 mb-3 mb-md-0">
              <input
                type="file"
                multiple
                onChange={handleFileChange}
                className="form-control"
                disabled={isProcessing}
                accept=".pptx,.zip"
              />
            </div>
            <div className="col-md-4">
              <button
                onClick={handleDownloadSigma}
                className="btn btn-primary w-100"
                disabled={isProcessing || files.length === 0}
              >
                {isProcessing ? (
                  <>
                    <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                    Generating Sigma Rules...
                  </>
                ) : (
                  "Download Sigma Rules"
                )}
              </button>
            </div>
          </div>

          {message && (
            <div className={`alert mt-3 ${message.includes("failed") || message.includes("Error") ? 'alert-danger' : 'alert-success'}`} role="alert">
              {message}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;