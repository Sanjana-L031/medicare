import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';
import api from '../../services/api';
import { healthProfileAPI, userAPI } from '../../services/api';
import styles from './HealthRecords.module.css';

const HealthRecords = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { t } = useLanguage();
  const [searchParams, setSearchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState(searchParams.get('tab') || 'overview');
  
  // State
  const [reports, setReports] = useState([]);
  const [healthProfile, setHealthProfile] = useState(null);
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [reportType, setReportType] = useState('general');
  const [notes, setNotes] = useState('');
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [processingStatus, setProcessingStatus] = useState({});
  const [aiAnalysis, setAiAnalysis] = useState(null);
  const [loadingAnalysis, setLoadingAnalysis] = useState(false);
  const [selectedComparison, setSelectedComparison] = useState(null);
  const [editingHistory, setEditingHistory] = useState(false);
  const [historyFormData, setHistoryFormData] = useState({
    existing_conditions: [],
    allergies: [],
    previous_surgeries: [],
    chronic_conditions: [],
    family_medical_history: [],
    medical_notes: ''
  });
  
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    const tab = searchParams.get('tab') || 'overview';
    setActiveTab(tab);
  }, [searchParams]);

  useEffect(() => {
    // Poll processing status for pending reports
    const pendingReports = reports.filter(
      r => r.processing_status === 'pending' || r.processing_status === 'processing'
    );
    
    if (pendingReports.length > 0) {
      const interval = setInterval(() => {
        pendingReports.forEach(report => {
          checkProcessingStatus(report.id);
        });
      }, 3000);
      
      return () => clearInterval(interval);
    }
  }, [reports]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [reportsRes, profileRes, dashboardRes] = await Promise.all([
        api.get('/api/v1/medical-reports/'),
        healthProfileAPI.get().catch(() => ({ data: null })),
        userAPI.getDashboard().catch(() => ({ data: null }))
      ]);
      
      setReports(reportsRes.data.reports || []);
      setHealthProfile(profileRes.data);
      setDashboardData(dashboardRes.data);
      setLoading(false);
    } catch (err) {
      console.error('Error fetching data:', err);
      setError(t('errors.failedToLoad') || 'Failed to load health records');
      setLoading(false);
    }
  };

  const handleTabChange = (tab) => {
    setActiveTab(tab);
    setSearchParams({ tab });
  };

  const checkProcessingStatus = async (reportId) => {
    try {
      const response = await api.get(`/api/v1/medical-reports/${reportId}/status`);
      setProcessingStatus(prev => ({
        ...prev,
        [reportId]: response.data
      }));
      
      if (response.data.status === 'completed' || response.data.status === 'failed') {
        fetchData();
      }
    } catch (err) {
      console.error('Error checking status:', err);
    }
  };

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file) {
      handleFileUpload(file);
    }
  };

  const handleFileUpload = async (file) => {
    const allowedTypes = ['application/pdf', 'image/jpeg', 'image/jpg', 'image/png'];
    if (!allowedTypes.includes(file.type)) {
      setError(t('healthRecords.uploadError') || 'Invalid file type. Please upload PDF, JPG, JPEG, or PNG files.');
      return;
    }

    const maxSize = 10 * 1024 * 1024;
    if (file.size > maxSize) {
      setError('File too large. Maximum size is 10MB.');
      return;
    }

    setUploading(true);
    setUploadProgress(0);
    setError(null);
    setSuccess(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('report_type', reportType);
    if (notes) {
      formData.append('notes', notes);
    }

    try {
      const response = await api.post('/api/v1/medical-reports/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (progressEvent) => {
          const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          setUploadProgress(percentCompleted);
        },
      });

      setSuccess(t('healthRecords.uploadSuccess'));
      setNotes('');
      setReportType('general');
      
      if (fileInputRef.current) fileInputRef.current.value = '';
      if (cameraInputRef.current) cameraInputRef.current.value = '';
      
      await fetchData();
      
      if (response.data.id) {
        checkProcessingStatus(response.data.id);
      }
    } catch (err) {
      console.error('Upload error:', err);
      setError(err.response?.data?.detail || t('healthRecords.uploadError'));
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleDeleteReport = async (reportId) => {
    if (!window.confirm('Are you sure you want to delete this report?')) {
      return;
    }

    try {
      await api.delete(`/api/v1/medical-reports/${reportId}`);
      setSuccess('Report deleted successfully');
      await fetchData();
    } catch (err) {
      console.error('Error deleting report:', err);
      setError('Failed to delete report');
    }
  };

  const handleAnalyzeReport = async (reportId) => {
    try {
      setLoadingAnalysis(true);
      setError(null);
      const response = await api.get(`/api/v1/medical-reports/${reportId}/analyze`, {
        timeout: 180000
      });
      setAiAnalysis(response.data);
      setSuccess('AI analysis generated successfully!');
    } catch (err) {
      console.error('Error analyzing report:', err);
      if (err.code === 'ECONNABORTED') {
        setError('AI analysis is taking longer than expected. Please try again.');
      } else if (err.response?.status === 401) {
        setError('Session expired. Please log in again.');
        setTimeout(() => navigate('/login'), 2000);
      } else {
        setError(err.response?.data?.detail || 'Failed to generate AI analysis');
      }
    } finally {
      setLoadingAnalysis(false);
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  // Medical History editing functions
  const handleEditHistory = () => {
    if (healthProfile) {
      setHistoryFormData({
        existing_conditions: healthProfile.existing_conditions || [],
        allergies: healthProfile.allergies || [],
        previous_surgeries: healthProfile.previous_surgeries || [],
        chronic_conditions: healthProfile.chronic_conditions || [],
        family_medical_history: healthProfile.family_medical_history || [],
        medical_notes: healthProfile.medical_notes || ''
      });
    }
    setEditingHistory(true);
  };

  const handleCancelEditHistory = () => {
    setEditingHistory(false);
    setError(null);
  };

  const handleArrayInputChange = (field, value) => {
    const items = value.split(',').map(item => item.trim()).filter(item => item);
    setHistoryFormData(prev => ({ ...prev, [field]: items }));
  };

  const handleHistoryInputChange = (e) => {
    const { name, value } = e.target;
    setHistoryFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSaveHistory = async () => {
    try {
      setError(null);
      setSuccess(null);
      
      // Preserve basic health info from current profile
      const updateData = {
        ...historyFormData,
        age: healthProfile?.age,
        height: healthProfile?.height,
        weight: healthProfile?.weight,
        blood_group: healthProfile?.blood_group,
        smoking_status: healthProfile?.smoking_status,
        alcohol_consumption: healthProfile?.alcohol_consumption,
        physical_activity: healthProfile?.physical_activity,
        sleep_hours: healthProfile?.sleep_hours,
        dietary_preferences: healthProfile?.dietary_preferences,
        emergency_contact: healthProfile?.emergency_contact
      };

      if (healthProfile) {
        await healthProfileAPI.update(updateData);
        setSuccess('Medical history updated successfully!');
      } else {
        await healthProfileAPI.create(updateData);
        setSuccess('Medical history created successfully!');
      }
      
      await fetchData();
      setEditingHistory(false);
      
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      console.error('Error saving medical history:', err);
      setError('Failed to save medical history. Please try again.');
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return styles.statusCompleted;
      case 'processing': return styles.statusProcessing;
      case 'failed': return styles.statusFailed;
      default: return styles.statusPending;
    }
  };

  if (loading) {
    return (
      <div className={styles.healthRecords}>
        <div className={styles.loading}>
          <div className={styles.spinner}></div>
          <p>{t('common.loading') || 'Loading health records...'}</p>
        </div>
      </div>
    );
  }

  const health_summary = dashboardData?.health_summary;
  const health_timeline = dashboardData?.health_timeline || [];

  return (
    <div className={styles.healthRecords}>
      {/* Header */}
      <div className={styles.header}>
        <div>
          <h1>{t('healthRecords.title')}</h1>
          <p className={styles.subtitle}>{t('healthRecords.subtitle')}</p>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className={styles.tabs}>
        <button
          className={`${styles.tab} ${activeTab === 'overview' ? styles.activeTab : ''}`}
          onClick={() => handleTabChange('overview')}
        >
          {t('healthRecords.tabs.overview')}
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'reports' ? styles.activeTab : ''}`}
          onClick={() => handleTabChange('reports')}
        >
          {t('healthRecords.tabs.reports')}
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'comparisons' ? styles.activeTab : ''}`}
          onClick={() => handleTabChange('comparisons')}
        >
          {t('healthRecords.comparison.title')}
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'history' ? styles.activeTab : ''}`}
          onClick={() => handleTabChange('history')}
        >
          {t('healthRecords.history.title')}
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'timeline' ? styles.activeTab : ''}`}
          onClick={() => handleTabChange('timeline')}
        >
          {t('healthRecords.timeline.title')}
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'documents' ? styles.activeTab : ''}`}
          onClick={() => handleTabChange('documents')}
        >
          {t('healthRecords.tabs.documents')}
        </button>
      </div>

      {/* Error/Success Messages */}
      {error && (
        <div className={styles.alert} style={{ backgroundColor: '#fee', color: '#c33', borderLeft: '4px solid #dc3545' }}>
          ❌ {error}
          <button onClick={() => setError(null)} className={styles.closeBtn}>×</button>
        </div>
      )}

      {success && (
        <div className={styles.alert} style={{ backgroundColor: '#efe', color: '#3a3', borderLeft: '4px solid #28a745' }}>
          ✅ {success}
          <button onClick={() => setSuccess(null)} className={styles.closeBtn}>×</button>
        </div>
      )}

      {/* Tab Content */}
      <div className={styles.tabContent}>
        {/* OVERVIEW TAB */}
        {activeTab === 'overview' && (
          <div className={styles.overviewTab}>
            <div className={styles.statsGrid}>
              <div className={styles.statCard}>
                <div className={styles.statIcon}>📋</div>
                <div className={styles.statContent}>
                  <div className={styles.statValue}>{reports.length}</div>
                  <div className={styles.statLabel}>{t('healthRecords.totalRecords') || 'Total Records'}</div>
                </div>
              </div>
              <div className={styles.statCard}>
                <div className={styles.statIcon}>📄</div>
                <div className={styles.statContent}>
                  <div className={styles.statValue}>
                    {reports.filter(r => r.processing_status === 'completed').length}
                  </div>
                  <div className={styles.statLabel}>{t('healthRecords.processedReports') || 'Processed Reports'}</div>
                </div>
              </div>
              <div className={styles.statCard}>
                <div className={styles.statIcon}>⏳</div>
                <div className={styles.statContent}>
                  <div className={styles.statValue}>
                    {reports.filter(r => r.processing_status === 'processing').length}
                  </div>
                  <div className={styles.statLabel}>{t('healthRecords.processing')}</div>
                </div>
              </div>
              <div className={styles.statCard}>
                <div className={styles.statIcon}>🏥</div>
                <div className={styles.statContent}>
                  <div className={styles.statValue}>
                    {health_summary?.existing_conditions?.length || 0}
                  </div>
                  <div className={styles.statLabel}>Conditions</div>
                </div>
              </div>
            </div>

            <div className={styles.overviewGrid}>
              {/* Recent Reports */}
              <div className={styles.overviewSection}>
                <h2>📄 {t('healthRecords.recentReports')}</h2>
                {reports.slice(0, 5).length > 0 ? (
                  <div className={styles.recentList}>
                    {reports.slice(0, 5).map((report) => (
                      <div key={report.id} className={styles.recentItem}>
                        <div className={styles.recentIcon}>
                          {report.mime_type === 'application/pdf' ? '📄' : '🖼️'}
                        </div>
                        <div className={styles.recentContent}>
                          <div className={styles.recentTitle}>{report.original_filename}</div>
                          <div className={styles.recentMeta}>
                            {formatDate(report.uploaded_at)} • {report.report_type.replace('_', ' ')}
                          </div>
                        </div>
                        <button
                          onClick={() => navigate(`/health-records/${report.id}`)}
                          className={styles.viewBtn}
                        >
                          View
                        </button>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className={styles.emptyText}>{t('healthRecords.noReports')}</p>
                )}
              </div>

              {/* Important Conditions */}
              {health_summary?.existing_conditions && health_summary.existing_conditions.length > 0 && (
                <div className={styles.overviewSection}>
                  <h2>🏥 {t('healthRecords.history.conditions')}</h2>
                  <div className={styles.tagList}>
                    {health_summary.existing_conditions.map((condition, idx) => (
                      <span key={idx} className={styles.conditionTag}>{condition}</span>
                    ))}
                  </div>
                </div>
              )}

              {/* Allergies */}
              {health_summary?.allergies && health_summary.allergies.length > 0 && (
                <div className={styles.overviewSection}>
                  <h2>⚠️ {t('healthRecords.history.allergies')}</h2>
                  <div className={styles.tagList}>
                    {health_summary.allergies.map((allergy, idx) => (
                      <span key={idx} className={styles.allergyTag}>{allergy}</span>
                    ))}
                  </div>
                </div>
              )}

              {/* Recent Health Events */}
              {health_timeline.length > 0 && (
                <div className={styles.overviewSection}>
                  <h2>📅 {t('healthRecords.recentHealthEvents') || 'Recent Health Events'}</h2>
                  <div className={styles.eventsList}>
                    {health_timeline.slice(0, 5).map((event, idx) => (
                      <div key={idx} className={styles.eventItem}>
                        <span className={styles.eventIcon}>
                          {event.type === 'report' ? '📄' : '💊'}
                        </span>
                        <span className={styles.eventText}>{event.title}</span>
                        <span className={styles.eventDate}>{formatDate(event.date)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* MEDICAL REPORTS TAB */}
        {activeTab === 'reports' && (
          <div className={styles.reportsTab}>
            {/* Upload Section */}
            <div className={styles.uploadSection}>
              <h2>📤 Upload New Report</h2>
              <div className={styles.uploadForm}>
                <div className={styles.formGroup}>
                  <label>Report Type</label>
                  <select 
                    value={reportType} 
                    onChange={(e) => setReportType(e.target.value)}
                    className={styles.select}
                    disabled={uploading}
                  >
                    <option value="general">General Report</option>
                    <option value="blood_test">Blood Test</option>
                    <option value="urine_test">Urine Test</option>
                    <option value="imaging">Imaging (X-Ray, CT, MRI)</option>
                    <option value="pathology">Pathology Report</option>
                    <option value="prescription">Prescription</option>
                    <option value="other">Other</option>
                  </select>
                </div>

                <div className={styles.formGroup}>
                  <label>Notes (Optional)</label>
                  <textarea
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Add any notes about this report..."
                    className={styles.textarea}
                    disabled={uploading}
                    rows="2"
                  />
                </div>

                <div className={styles.uploadButtons}>
                  <input
                    type="file"
                    ref={fileInputRef}
                    onChange={handleFileSelect}
                    accept=".pdf,.jpg,.jpeg,.png"
                    style={{ display: 'none' }}
                    disabled={uploading}
                  />
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    className={styles.uploadBtn}
                    disabled={uploading}
                  >
                    📁 Choose File
                  </button>

                  <input
                    type="file"
                    ref={cameraInputRef}
                    onChange={handleFileSelect}
                    accept="image/*"
                    capture="environment"
                    style={{ display: 'none' }}
                    disabled={uploading}
                  />
                  <button
                    onClick={() => cameraInputRef.current?.click()}
                    className={styles.cameraBtn}
                    disabled={uploading}
                  >
                    📷 Take Photo
                  </button>
                </div>

                {uploading && (
                  <div className={styles.progressContainer}>
                    <div className={styles.progressBar}>
                      <div 
                        className={styles.progressFill} 
                        style={{ width: `${uploadProgress}%` }}
                      />
                    </div>
                    <p className={styles.progressText}>Uploading... {uploadProgress}%</p>
                  </div>
                )}
              </div>
            </div>

            {/* Reports List */}
            <div className={styles.reportsList}>
              <h2>📋 Your Medical Reports</h2>
              {reports.length === 0 ? (
                <div className={styles.emptyState}>
                  <div className={styles.emptyIcon}>📄</div>
                  <p>No reports uploaded yet</p>
                  <p className={styles.subtext}>Upload your first medical report to get started</p>
                </div>
              ) : (
                <div className={styles.reportsGrid}>
                  {reports.map((report) => {
                    const status = processingStatus[report.id] || { 
                      status: report.processing_status,
                      progress: 0
                    };
                    
                    return (
                      <div key={report.id} className={styles.reportCard}>
                        <div className={styles.reportHeader}>
                          <div className={styles.reportIcon}>
                            {report.mime_type === 'application/pdf' ? '📄' : '🖼️'}
                          </div>
                          <div className={styles.reportInfo}>
                            <h3>{report.report_type.replace('_', ' ').toUpperCase()}</h3>
                            <p className={styles.reportMeta}>
                              {formatFileSize(report.file_size)} • {formatDate(report.uploaded_at)}
                            </p>
                          </div>
                        </div>

                        <div className={styles.reportStatus}>
                          <span className={`${styles.statusBadge} ${getStatusColor(status.status)}`}>
                            {status.status}
                          </span>
                          {status.progress > 0 && status.progress < 100 && (
                            <div className={styles.miniProgress}>
                              <div 
                                className={styles.miniProgressFill} 
                                style={{ width: `${status.progress}%` }}
                              />
                            </div>
                          )}
                        </div>

                        <div className={styles.reportActions}>
                          <button
                            onClick={() => navigate(`/health-records/${report.id}`)}
                            className={styles.actionBtn}
                            title="View details"
                          >
                            👁️ View
                          </button>
                          {status.status === 'completed' && (
                            <button
                              onClick={() => handleAnalyzeReport(report.id)}
                              className={styles.actionBtn}
                              title="AI Analysis"
                            >
                              🤖 Analyze
                            </button>
                          )}
                          <button
                            onClick={() => handleDeleteReport(report.id)}
                            className={`${styles.actionBtn} ${styles.deleteBtn}`}
                            title="Delete"
                          >
                            🗑️ Delete
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}

        {/* COMPARISONS TAB */}
        {activeTab === 'comparisons' && (
          <div className={styles.comparisonsTab}>
            <h2>📈 Report Comparisons</h2>
            <p className={styles.description}>
              Compare your test parameters across reports to track changes over time.
            </p>

            {(() => {
              // ── Helper: parse reference range string → {lo, hi} ──
              const parseRefRange = (refStr) => {
                if (!refStr) return null;
                const cleaned = refStr.replace(/,/g, '').trim();
                // Match patterns like "13.5 - 17.5" or "4000-11000" or "40–52"  
                const m = cleaned.match(/([\d.]+)\s*[-–—]\s*([\d.]+)/);
                if (m && m[1] && m[2]) {
                  const lo = parseFloat(m[1]);
                  const hi = parseFloat(m[2]);
                  if (!isNaN(lo) && !isNaN(hi) && lo < hi) {
                    return { lo, hi };
                  }
                }
                return null;
              };

              // ── Helper: compute Y axis bounds + map points ──
              const buildPts = (sortedData, chartW, chartH) => {
                if (!sortedData || sortedData.length === 0) return [];
                
                const refParsed = parseRefRange(sortedData[0]?.reference_range);
                const dataValues = sortedData.map(d => d.value).filter(v => !isNaN(v));
                
                if (dataValues.length === 0) return [];
                
                const dataMin = Math.min(...dataValues);
                const dataMax = Math.max(...dataValues);
                
                let axisLo, axisHi;
                if (refParsed && refParsed.lo !== refParsed.hi) {
                  // Use reference range as base, expand if data goes outside
                  axisLo = Math.min(refParsed.lo, dataMin);
                  axisHi = Math.max(refParsed.hi, dataMax);
                  // Add 15% padding on each side
                  const range = axisHi - axisLo;
                  axisLo = axisLo - (range * 0.15);
                  axisHi = axisHi + (range * 0.15);
                } else {
                  const range = dataMax - dataMin;
                  const pad = range > 0 ? range * 0.25 : Math.abs(dataMax) * 0.2 || 1;
                  axisLo = dataMin - pad;
                  axisHi = dataMax + pad;
                }
                
                // Ensure valid range
                if (axisLo >= axisHi) {
                  const mid = (axisLo + axisHi) / 2;
                  axisLo = mid - 1;
                  axisHi = mid + 1;
                }
                
                const axisRange = axisHi - axisLo;
                const PAD = 6;
                
                return sortedData.map((d, i) => ({
                  x: sortedData.length === 1 ? chartW / 2 : (i / (sortedData.length - 1)) * chartW,
                  y: PAD + (1 - (d.value - axisLo) / axisRange) * (chartH - 2 * PAD),
                  d, axisLo, axisHi, refParsed
                }));
              };

              // ── Collect all completed reports with parameters ──
              const completedReports = reports.filter(
                r => r.processing_status === 'completed' && r.parameters && r.parameters.length > 0
              );

              if (completedReports.length === 0) {
                return (
                  <div className={styles.emptyState}>
                    <div className={styles.emptyIcon}>📊</div>
                    <p>No processed reports with parameters yet.</p>
                    <p className={styles.subtext}>
                      Upload and process medical reports (blood tests, etc.) to see comparisons here.
                    </p>
                  </div>
                );
              }

              // Build parameter map — include ALL parameters from ALL reports
              const paramMap = {};
              completedReports.forEach(report => {
                const date = report.report_date || report.uploaded_at;
                (report.parameters || []).forEach(param => {
                  const num = parseFloat(String(param.value).replace(/,/g, ''));
                  if (isNaN(num)) return;
                  const key = param.test_name;
                  if (!paramMap[key]) paramMap[key] = [];
                  paramMap[key].push({
                    date,
                    value: num,
                    unit: param.unit || '',
                    status: param.status || 'normal',
                    reference_range: param.reference_range || '',
                    reportType: report.report_type
                  });
                });
              });

              // Sort each param's readings by date
              Object.values(paramMap).forEach(arr =>
                arr.sort((a, b) => new Date(a.date) - new Date(b.date))
              );

              // ALL params, most readings first
              const params = Object.entries(paramMap)
                .sort((a, b) => b[1].length - a[1].length);

              const chartH = 80;
              const chartW = 300;

              return (
                <div>
                  {/* Summary banner */}
                  <div style={{
                    background: '#f0fdf4', border: '1px solid #bbf7d0',
                    borderRadius: '8px', padding: '12px 16px',
                    marginBottom: '1.5rem', display: 'flex', gap: '2rem',
                    flexWrap: 'wrap', alignItems: 'center'
                  }}>
                    <span>📋 <strong>{completedReports.length}</strong> processed report{completedReports.length !== 1 ? 's' : ''}</span>
                    <span>🔬 <strong>{params.length}</strong> parameter{params.length !== 1 ? 's' : ''} tracked</span>
                    <span>📅 Range: <strong>
                      {formatDate(completedReports[completedReports.length - 1]?.uploaded_at)} – {formatDate(completedReports[0]?.uploaded_at)}
                    </strong></span>
                  </div>

                  {/* Parameter cards */}
                  <div style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))',
                    gap: '1rem'
                  }}>
                    {params.map(([paramName, readings]) => {
                      const latest = readings[readings.length - 1];

                      // Trend
                      let trend = 'stable', trendLabel = '→ Stable', trendColor = '#6b7280';
                      if (readings.length >= 2) {
                        const prev = readings[readings.length - 2].value;
                        const diff = latest.value - prev;
                        const pct = prev !== 0 ? Math.abs((diff / prev) * 100).toFixed(1) : '0.0';
                        if (diff > 0) { trend = 'up'; trendLabel = `↑ ${pct}%`; trendColor = '#d97706'; }
                        else if (diff < 0) { trend = 'down'; trendLabel = `↓ ${pct}%`; trendColor = '#059669'; }
                      }

                      const statusColor = latest.status === 'high' ? '#ef4444'
                        : latest.status === 'low' ? '#f59e0b' : '#10b981';

                      // Chart points with reference-range-anchored Y axis
                      const pts = buildPts(readings, chartW, chartH);
                      const refParsed = pts[0]?.refParsed;
                      const axisLo = pts[0]?.axisLo;
                      const axisHi = pts[0]?.axisHi;
                      const axisRange = (axisHi - axisLo) || 1;
                      const PAD = 6;

                      return (
                        <div key={paramName} style={{
                          background: '#fff', border: `1px solid ${latest.status === 'high' ? '#fca5a5' : latest.status === 'low' ? '#fde68a' : '#e5e7eb'}`,
                          borderRadius: '10px', padding: '1rem',
                          boxShadow: '0 1px 3px rgba(0,0,0,0.07)'
                        }}>
                          {/* Card header */}
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.5rem' }}>
                            <div>
                              <div style={{ fontWeight: 700, fontSize: '0.92rem', color: '#1f2937' }} title={paramName}>
                                {paramName.length > 24 ? paramName.slice(0, 22) + '…' : paramName}
                              </div>
                              <div style={{ fontSize: '0.72rem', color: '#6b7280', marginTop: '1px' }}>
                                {latest.reportType?.replace(/_/g, ' ')}
                              </div>
                            </div>
                            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '3px' }}>
                              <span style={{
                                fontSize: '0.72rem', fontWeight: 700, padding: '3px 8px',
                                borderRadius: '12px', color: trendColor,
                                background: trend === 'up' ? '#fef3c7' : trend === 'down' ? '#d1fae5' : '#f3f4f6'
                              }}>{trendLabel}</span>
                              {latest.status && latest.status !== 'normal' && (
                                <span style={{
                                  fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase',
                                  padding: '2px 6px', borderRadius: '4px',
                                  color: statusColor,
                                  background: latest.status === 'high' ? '#fee2e2' : '#fef3c7'
                                }}>{latest.status}</span>
                              )}
                            </div>
                          </div>

                          {/* Latest value */}
                          <div style={{ display: 'flex', alignItems: 'baseline', gap: '5px', marginBottom: '0.6rem' }}>
                            <span style={{ fontSize: '1.5rem', fontWeight: 800, color: statusColor }}>{latest.value}</span>
                            <span style={{ fontSize: '0.82rem', color: '#6b7280' }}>{latest.unit}</span>
                          </div>

                          {/* SVG chart with reference-range-anchored Y axis */}
                          <svg viewBox={`0 0 ${chartW} ${chartH}`} style={{ width: '100%', height: `${chartH}px`, display: 'block' }}>
                            {/* Reference range band (green zone) */}
                            {refParsed && (() => {
                              const bandTop = PAD + (1 - (refParsed.hi - axisLo) / axisRange) * (chartH - 2 * PAD);
                              const bandBot = PAD + (1 - (refParsed.lo - axisLo) / axisRange) * (chartH - 2 * PAD);
                              return (
                                <rect x="0" y={Math.max(0, bandTop)} width={chartW}
                                  height={Math.min(chartH, bandBot) - Math.max(0, bandTop)}
                                  fill="#d1fae5" fillOpacity="0.5" />
                              );
                            })()}
                            {/* Midline */}
                            <line x1="0" y1={chartH / 2} x2={chartW} y2={chartH / 2}
                              stroke="#f3f4f6" strokeWidth="1" strokeDasharray="4 3" />
                            {/* Trend line */}
                            {readings.length >= 2 && (
                              <polyline
                                points={pts.map(p => `${p.x},${p.y}`).join(' ')}
                                fill="none" stroke={statusColor} strokeWidth="2.5"
                                strokeLinecap="round" strokeLinejoin="round"
                              />
                            )}
                            {/* Dots */}
                            {pts.map((p, i) => (
                              <circle key={i} cx={p.x} cy={p.y}
                                r={i === pts.length - 1 ? 6 : 4}
                                fill={p.d.status === 'high' ? '#ef4444' : p.d.status === 'low' ? '#f59e0b' : '#10b981'}
                                stroke="#fff" strokeWidth="2"
                              />
                            ))}
                          </svg>

                          {/* All readings table */}
                          <div style={{ marginTop: '0.6rem', borderTop: '1px solid #f3f4f6', paddingTop: '0.4rem' }}>
                            {readings.map((r, i) => (
                              <div key={i} style={{
                                display: 'flex', justifyContent: 'space-between',
                                fontSize: '0.76rem', padding: '2px 0',
                                fontWeight: i === readings.length - 1 ? 600 : 400,
                                color: i === readings.length - 1 ? '#1f2937' : '#6b7280'
                              }}>
                                <span>{formatDate(r.date)}</span>
                                <span style={{ color: r.status === 'high' ? '#ef4444' : r.status === 'low' ? '#f59e0b' : 'inherit' }}>
                                  {r.value} {r.unit}
                                </span>
                              </div>
                            ))}
                          </div>

                          {latest.reference_range && (
                            <div style={{ fontSize: '0.7rem', color: '#6b7280', marginTop: '4px' }}>
                              Normal: {latest.reference_range}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              );
            })()}
          </div>
        )}

        {/* MEDICAL HISTORY TAB */}
        {activeTab === 'history' && (
          <div className={styles.historyTab}>
            <div className={styles.historyHeader}>
              <div>
                <h2>🏥 Medical History</h2>
                <p className={styles.description}>
                  Your comprehensive medical history including conditions, allergies, surgeries, and family history.
                </p>
              </div>
              {!editingHistory && (
                <button onClick={handleEditHistory} className={styles.editHistoryBtn}>
                  ✏️ Edit History
                </button>
              )}
            </div>

            {!editingHistory ? (
              <>
                <div className={styles.historyGrid}>
                  {/* Conditions */}
                  <div className={styles.historySection}>
                    <h3>🏥 Existing Conditions</h3>
                    {health_summary?.existing_conditions && health_summary.existing_conditions.length > 0 ? (
                      <ul className={styles.historyList}>
                        {health_summary.existing_conditions.map((condition, idx) => (
                          <li key={idx}>{condition}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className={styles.emptyText}>No conditions recorded</p>
                    )}
                  </div>

                  {/* Allergies */}
                  <div className={styles.historySection}>
                    <h3>⚠️ Allergies</h3>
                    {health_summary?.allergies && health_summary.allergies.length > 0 ? (
                      <ul className={styles.historyList}>
                        {health_summary.allergies.map((allergy, idx) => (
                          <li key={idx} className={styles.allergyItem}>{allergy}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className={styles.emptyText}>No allergies recorded</p>
                    )}
                  </div>

                  {/* Surgeries */}
                  <div className={styles.historySection}>
                    <h3>🔪 Previous Surgeries</h3>
                    {healthProfile?.previous_surgeries && healthProfile.previous_surgeries.length > 0 ? (
                      <ul className={styles.historyList}>
                        {healthProfile.previous_surgeries.map((surgery, idx) => (
                          <li key={idx}>{surgery}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className={styles.emptyText}>No surgeries recorded</p>
                    )}
                  </div>

                  {/* Chronic Conditions */}
                  <div className={styles.historySection}>
                    <h3>💊 Chronic Conditions</h3>
                    {healthProfile?.chronic_conditions && healthProfile.chronic_conditions.length > 0 ? (
                      <ul className={styles.historyList}>
                        {healthProfile.chronic_conditions.map((condition, idx) => (
                          <li key={idx}>{condition}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className={styles.emptyText}>No chronic conditions recorded</p>
                    )}
                  </div>

                  {/* Family History */}
                  <div className={styles.historySection}>
                    <h3>👨‍👩‍👧‍👦 Family Medical History</h3>
                    {healthProfile?.family_medical_history && healthProfile.family_medical_history.length > 0 ? (
                      <ul className={styles.historyList}>
                        {healthProfile.family_medical_history.map((history, idx) => (
                          <li key={idx}>{history}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className={styles.emptyText}>No family history recorded</p>
                    )}
                  </div>

                  {/* Medical Notes */}
                  <div className={styles.historySection}>
                    <h3>📝 Medical Notes</h3>
                    {healthProfile?.medical_notes ? (
                      <p className={styles.notesText}>{healthProfile.medical_notes}</p>
                    ) : (
                      <p className={styles.emptyText}>No medical notes</p>
                    )}
                  </div>
                </div>
              </>
            ) : (
              <div className={styles.editHistoryForm}>
                <div className={styles.formSection}>
                  <h3>🏥 Existing Conditions</h3>
                  <input
                    type="text"
                    placeholder="Diabetes, Hypertension (comma-separated)"
                    value={historyFormData.existing_conditions.join(', ')}
                    onChange={(e) => handleArrayInputChange('existing_conditions', e.target.value)}
                    className={styles.historyInput}
                  />
                </div>

                <div className={styles.formSection}>
                  <h3>⚠️ Allergies</h3>
                  <input
                    type="text"
                    placeholder="Penicillin, Peanuts (comma-separated)"
                    value={historyFormData.allergies.join(', ')}
                    onChange={(e) => handleArrayInputChange('allergies', e.target.value)}
                    className={styles.historyInput}
                  />
                </div>

                <div className={styles.formSection}>
                  <h3>🔪 Previous Surgeries</h3>
                  <input
                    type="text"
                    placeholder="Appendectomy 2015, Knee Surgery 2020 (comma-separated)"
                    value={historyFormData.previous_surgeries.join(', ')}
                    onChange={(e) => handleArrayInputChange('previous_surgeries', e.target.value)}
                    className={styles.historyInput}
                  />
                </div>

                <div className={styles.formSection}>
                  <h3>💊 Chronic Conditions</h3>
                  <input
                    type="text"
                    placeholder="Asthma, Arthritis (comma-separated)"
                    value={historyFormData.chronic_conditions.join(', ')}
                    onChange={(e) => handleArrayInputChange('chronic_conditions', e.target.value)}
                    className={styles.historyInput}
                  />
                </div>

                <div className={styles.formSection}>
                  <h3>👨‍👩‍👧‍👦 Family Medical History</h3>
                  <input
                    type="text"
                    placeholder="Father - Heart Disease, Mother - Diabetes (comma-separated)"
                    value={historyFormData.family_medical_history.join(', ')}
                    onChange={(e) => handleArrayInputChange('family_medical_history', e.target.value)}
                    className={styles.historyInput}
                  />
                </div>

                <div className={styles.formSection}>
                  <h3>📝 Medical Notes</h3>
                  <textarea
                    name="medical_notes"
                    placeholder="Any additional medical information..."
                    value={historyFormData.medical_notes}
                    onChange={handleHistoryInputChange}
                    className={styles.historyTextarea}
                    rows="4"
                  />
                </div>

                <div className={styles.editHistoryActions}>
                  <button onClick={handleSaveHistory} className={styles.saveHistoryBtn}>
                    💾 Save History
                  </button>
                  <button onClick={handleCancelEditHistory} className={styles.cancelHistoryBtn}>
                    Cancel
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TIMELINE TAB */}
        {activeTab === 'timeline' && (
          <div className={styles.timelineTab}>
            <h2>📅 Health Timeline</h2>
            <p className={styles.description}>
              A chronological view of your health events, reports, and updates.
            </p>

            {health_timeline.length > 0 ? (
              <div className={styles.timeline}>
                {health_timeline.map((event, idx) => (
                  <div key={idx} className={styles.timelineItem}>
                    <div className={styles.timelineDot}></div>
                    <div className={styles.timelineContent}>
                      <div className={styles.timelineDate}>{formatDate(event.date)}</div>
                      <div className={styles.timelineCard}>
                        <div className={styles.timelineIcon}>
                          {event.type === 'report' ? '📄' : event.type === 'medicine' ? '💊' : '📋'}
                        </div>
                        <div className={styles.timelineText}>
                          <h4>{event.title}</h4>
                          <p>{event.description}</p>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className={styles.emptyState}>
                <div className={styles.emptyIcon}>📅</div>
                <p>No health events recorded yet</p>
                <p className={styles.subtext}>Your health timeline will appear here as you add records</p>
              </div>
            )}
          </div>
        )}

        {/* DOCUMENTS TAB */}
        {activeTab === 'documents' && (
          <div className={styles.documentsTab}>
            <h2>📎 Medical Documents</h2>
            <p className={styles.description}>
              Secure storage for all your uploaded medical documents and reports.
            </p>

            {reports.length > 0 ? (
              <div className={styles.documentsGrid}>
                {reports.map((report) => (
                  <div key={report.id} className={styles.documentCard}>
                    <div className={styles.documentIcon}>
                      {report.mime_type === 'application/pdf' ? '📄' : '🖼️'}
                    </div>
                    <div className={styles.documentInfo}>
                      <h4>{report.original_filename}</h4>
                      <p className={styles.documentMeta}>
                        {formatFileSize(report.file_size)} • {formatDate(report.uploaded_at)}
                      </p>
                      <span className={styles.documentType}>
                        {report.report_type.replace('_', ' ')}
                      </span>
                    </div>
                    <div className={styles.documentActions}>
                      <button
                        onClick={() => navigate(`/health-records/${report.id}`)}
                        className={styles.documentBtn}
                      >
                        View
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className={styles.emptyState}>
                <div className={styles.emptyIcon}>📎</div>
                <p>No documents uploaded yet</p>
                <p className={styles.subtext}>Upload medical documents to keep them secure and organized</p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* AI Analysis Modal */}
      {aiAnalysis && (
        <div className={styles.modal} onClick={() => setAiAnalysis(null)}>
          <div className={styles.modalContent} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <h2>🤖 AI Analysis & Insights</h2>
              <button onClick={() => setAiAnalysis(null)} className={styles.closeModalBtn}>×</button>
            </div>
            <div className={styles.modalBody}>
              {aiAnalysis.findings && (
                <div className={styles.findingsSummary}>
                  <h3>📊 Key Findings Summary</h3>
                  <div className={styles.findingsGrid}>
                    <div className={styles.findingStat}>
                      <div className={styles.findingValue} style={{ color: '#28a745' }}>
                        {aiAnalysis.findings.within_range_count}
                      </div>
                      <div className={styles.findingLabel}>Within Range</div>
                    </div>
                    <div className={styles.findingStat}>
                      <div className={styles.findingValue} style={{ color: '#dc3545' }}>
                        {aiAnalysis.findings.outside_range_count}
                      </div>
                      <div className={styles.findingLabel}>Outside Range</div>
                    </div>
                    <div className={styles.findingStat}>
                      <div className={styles.findingValue} style={{ color: '#ffc107' }}>
                        {aiAnalysis.findings.needs_attention_count}
                      </div>
                      <div className={styles.findingLabel}>Needs Attention</div>
                    </div>
                  </div>
                </div>
              )}

              {aiAnalysis.ai_explanation && (
                <div className={styles.aiExplanation}>
                  <h3>💡 AI-Generated Explanation</h3>
                  <div className={styles.explanationText}>{aiAnalysis.ai_explanation}</div>
                </div>
              )}

              {aiAnalysis.findings?.needs_attention && aiAnalysis.findings.needs_attention.length > 0 && (
                <div className={styles.attentionSection}>
                  <h3>⚠️ Parameters Requiring Attention</h3>
                  {aiAnalysis.findings.needs_attention.map((param, idx) => (
                    <div key={idx} className={styles.attentionItem}>
                      <h4>{param.test_name}</h4>
                      <p><strong>Value:</strong> {param.value} {param.unit} 
                        {param.reference_range && ` (Normal: ${param.reference_range})`}
                      </p>
                      <p className={styles.paramExplanation}>{param.simple_explanation}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <div className={styles.modalFooter}>
              <button onClick={() => setAiAnalysis(null)} className={styles.closeBtn}>Close</button>
            </div>
          </div>
        </div>
      )}

      {/* Loading Analysis Overlay */}
      {loadingAnalysis && (
        <div className={styles.modal}>
          <div className={styles.loadingModal}>
            <div className={styles.spinner}></div>
            <h3>Analyzing Report with AI...</h3>
            <p>Using Ollama to generate insights</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default HealthRecords;
