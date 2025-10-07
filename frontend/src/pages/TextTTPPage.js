import React, { useState } from 'react';
import axios from 'axios';
import { API_BASE_URL } from '../config/api';

function TextTTPPage() {
  const [formData, setFormData] = useState({
    behavior: '',
    mitre_technique: '',
    category: '',
    product: '',
    detection_approach: ''
  });
  const [isGenerating, setIsGenerating] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
    // Clear error when user starts typing in detection_approach
    if (name === 'detection_approach' && error) {
      setError('');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    // Validate required field
    if (!formData.detection_approach.trim()) {
      setError('Detection approach is required and cannot be empty');
      return;
    }

    setIsGenerating(true);
    setError('');
    setResult(null);

    try {
      console.log('🔄 Generating Sigma rule from TTP text...');

      const response = await axios.post(`${API_BASE_URL}/text-ttp/generate-sigma`, formData, {
        headers: { 'Content-Type': 'application/json' }
      });

      if (response.data && response.data.status === 'success') {
        console.log('Response data:', response.data); // Debug log
        setResult(response.data);
        console.log('✅ Sigma rule generated successfully');
      } else {
        setError('Unexpected response format from server');
        console.error('❌ Unexpected response format');
      }
    } catch (err) {
      console.error('❌ Error generating sigma rule:', err);
      
      const errorMessage = err.response?.data?.detail || 
                          err.response?.data?.message || 
                          err.message || 
                          'Failed to generate sigma rule';
      setError(errorMessage);
    } finally {
      setIsGenerating(false);
    }
  };

  const downloadSigmaRule = () => {
    if (!result || !result.sigma_rule) return;
    
    const blob = new Blob([result.sigma_rule], { type: 'text/yaml' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', result.filename || 'sigma_rule.yml');
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  };

  const resetForm = () => {
    setFormData({
      behavior: '',
      mitre_technique: '',
      category: '',
      product: '',
      detection_approach: ''
    });
    setResult(null);
    setError('');
  };

  return (
    <div className="container mt-5">
      <h2 className="mb-4">Generate Sigma Rule from TTP Text</h2>
      
      <div className="row">
        <div className="col-lg-6">
          <div className="card">
            <div className="card-header">
              <h5 className="card-title mb-0">TTP Information</h5>
            </div>
            <div className="card-body">
              <form onSubmit={handleSubmit}>
                <div className="mb-3">
                  <label htmlFor="behavior" className="form-label">
                    Behavior Description <small className="text-muted">(optional)</small>
                  </label>
                  <textarea
                    id="behavior"
                    name="behavior"
                    className="form-control"
                    rows={3}
                    value={formData.behavior}
                    onChange={handleInputChange}
                    placeholder="Describe the malicious behavior..."
                    disabled={isGenerating}
                  />
                </div>

                <div className="mb-3">
                  <label htmlFor="mitre_technique" className="form-label">
                    MITRE Technique <small className="text-muted">(optional, e.g., T1055)</small>
                  </label>
                  <input
                    type="text"
                    id="mitre_technique"
                    name="mitre_technique"
                    className="form-control"
                    value={formData.mitre_technique}
                    onChange={handleInputChange}
                    placeholder="T1055, T1003.001, etc."
                    disabled={isGenerating}
                  />
                </div>

                <div className="row mb-3">
                  <div className="col-md-6">
                    <label htmlFor="category" className="form-label">
                      Log Source Category <small className="text-muted">(optional)</small>
                    </label>
                    <input
                      type="text"
                      id="category"
                      name="category"
                      className="form-control"
                      value={formData.category}
                      onChange={handleInputChange}
                      placeholder="process_creation, network_connection, etc."
                      disabled={isGenerating}
                    />
                  </div>
                  <div className="col-md-6">
                    <label htmlFor="product" className="form-label">
                      Log Source Product <small className="text-muted">(optional)</small>
                    </label>
                    <input
                      type="text"
                      id="product"
                      name="product"
                      className="form-control"
                      value={formData.product}
                      onChange={handleInputChange}
                      placeholder="windows, linux, sysmon, etc."
                      disabled={isGenerating}
                    />
                  </div>
                </div>

                <div className="mb-3">
                  <label htmlFor="detection_approach" className="form-label">
                    Detection Approach <span className="text-danger">*</span>
                  </label>
                  <textarea
                    id="detection_approach"
                    name="detection_approach"
                    className={`form-control ${error ? 'is-invalid' : ''}`}
                    rows={4}
                    value={formData.detection_approach}
                    onChange={handleInputChange}
                    placeholder="Describe how to detect this behavior (required)..."
                    disabled={isGenerating}
                    required
                  />
                  {error && (
                    <div className="invalid-feedback">
                      {error}
                    </div>
                  )}
                </div>

                <div className="d-grid gap-2 d-md-flex justify-content-md-between">
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={isGenerating || !formData.detection_approach.trim()}
                  >
                    {isGenerating ? (
                      <>
                        <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                        Generating...
                      </>
                    ) : (
                      'Generate Sigma Rule'
                    )}
                  </button>
                  <button
                    type="button"
                    className="btn btn-outline-secondary"
                    onClick={resetForm}
                    disabled={isGenerating}
                  >
                    Reset Form
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>

        <div className="col-lg-6">
          {result && (
            <div className="card">
              <div className="card-header d-flex justify-content-between align-items-center">
                <h5 className="card-title mb-0">Generated Sigma Rule</h5>
                <button
                  className="btn btn-success btn-sm"
                  onClick={downloadSigmaRule}
                >
                  Download YAML
                </button>
              </div>
              <div className="card-body">
                <div>
                  <h6>YAML Content:</h6>
                  <pre className="bg-light p-3 rounded" style={{fontSize: '0.85em', maxHeight: '400px', overflowY: 'auto'}}>
                    {result.sigma_rule}
                  </pre>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="mt-4">
        <div className="card">
          <div className="card-body">
            <h6 className="card-title">Instructions:</h6>
            <ul className="mb-0 small text-muted">
              <li><strong>Detection Approach</strong> is the only required field - describe how to detect the malicious behavior</li>
              <li><strong>Behavior Description</strong> helps provide context about what the attacker is doing</li>
              <li><strong>MITRE Technique</strong> should follow the format T#### or T####.### (e.g., T1055, T1003.001)</li>
              <li><strong>Log Source</strong> fields help specify where the detection should look for events</li>
              <li>The AI will generate appropriate title, description, and detection logic based on your inputs</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}

export default TextTTPPage;
