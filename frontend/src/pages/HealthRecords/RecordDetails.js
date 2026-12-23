import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useLanguage } from '../../context/LanguageContext';
import api from '../../services/api';
import ComparisonBar from '../../components/charts/ComparisonBar';
import styles from './RecordDetails.module.css';

const RecordDetails = () => {
  const { t } = useLanguage();
  const { reportId } = useParams();
  const navigate = useNavigate();
  
  const [report, setReport] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [comparisonLoading, setComparisonLoading] = useState(false);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('view');  // Default to view tab
  const [reportFileUrl, setReportFileUrl] = useState(null);
  const [reportFileBlob, setReportFileBlob] = useState(null);
  const [loadingFile, setLoadingFile] = useState(false);

  useEffect(() => {
    fetchReportDetails();
    
    // Cleanup blob URL on unmount
    return () => {
      if (reportFileBlob) {
        URL.revokeObjectURL(reportFileBlob);
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reportId]);

  const fetchReportDetails = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Fetch basic report details
      const reportResponse = await api.get(`/api/v1/medical-reports/${reportId}`);
      setReport(reportResponse.data);
      
      // Fetch the file as a blob with authentication
      await fetchReportFile(reportResponse.data);
      
      // If report is completed, fetch analysis
      if (reportResponse.data.processing_status === 'completed' && reportResponse.data.parameters && reportResponse.data.parameters.length > 0) {
        fetchAnalysis();
        fetchComparison();
      }
    } catch (err) {
      console.error('Error fetching report:', err);
      setError(t('healthRecords.recordDetails.failedToLoadImage'));
    } finally {
      setLoading(false);
    }
  };

  const fetchReportFile = async (reportData) => {
    try {
      setLoadingFile(true);
      
      // Fetch file as blob with authentication headers
      const response = await api.get(`/api/v1/medical-reports/${reportId}/download`, {
        responseType: 'blob'
      });
      
      // Create blob URL
      const blob = new Blob([response.data], { type: reportData.mime_type });
      const blobUrl = URL.createObjectURL(blob);
      
      setReportFileBlob(blobUrl);
      setReportFileUrl(`${process.env.REACT_APP_API_URL}/api/v1/medical-reports/${reportId}/download`);
    } catch (err) {
      console.error('Error fetching report file:', err);
      // Fallback to direct URL if blob fails
      setReportFileUrl(`${process.env.REACT_APP_API_URL}/api/v1/medical-reports/${reportId}/download`);
    } finally {
      setLoadingFile(false);
    }
  };

  const fetchAnalysis = async () => {
    try {
      setAnalysisLoading(true);
      const response = await api.get(`/api/v1/medical-reports/${reportId}/analyze`);
      setAnalysis(response.data);
    } catch (err) {
      console.error('Error fetching analysis:', err);
      // Don't show error to user, analysis is optional
    } finally {
      setAnalysisLoading(false);
    }
  };

  const fetchComparison = async () => {
    try {
      setComparisonLoading(true);
      const response = await api.get(`/api/v1/medical-reports/${reportId}/compare`);
      setComparison(response.data);
    } catch (err) {
      console.error('Error fetching comparison:', err);
      // Don't show error to user, comparison is optional
    } finally {
      setComparisonLoading(false);
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case 'normal':
      case 'within_range':
        return styles.statusNormal;
      case 'high':
      case 'above_range':
        return styles.statusHigh;
      case 'low':
      case 'below_range':
        return styles.statusLow;
      default:
        return styles.statusUnknown;
    }
  };

  const getStatusLabel = (statusCategory) => {
    switch (statusCategory) {
      case 'within_range':
        return t('healthRecords.recordDetails.withinReferenceRange');
      case 'above_range':
        return t('healthRecords.recordDetails.aboveReferenceRange');
      case 'below_range':
        return t('healthRecords.recordDetails.belowReferenceRange');
      default:
        return t('healthRecords.recordDetails.unableToDetermine');
    }
  };

  const renderSummary = () => {
    if (!report) return null;

    return (
      <div className={styles.section}>
        <h2>📋 {t('healthRecords.recordDetails.reportSummary')}</h2>
        
        <div className={styles.summaryGrid}>
          <div className={styles.summaryItem}>
            <label>{t('healthRecords.recordDetails.reportType')}</label>
            <span>{report.report_type.replace('_', ' ')}</span>
          </div>
          
          <div className={styles.summaryItem}>
            <label>{t('healthRecords.recordDetails.reportDate')}</label>
            <span>{formatDate(report.report_date || report.uploaded_at)}</span>
          </div>
          
          <div className={styles.summaryItem}>
            <label>{t('healthRecords.recordDetails.processingStatus')}</label>
            <span className={`${styles.badge} ${getStatusColor(report.processing_status)}`}>
              {report.processing_status}
            </span>
          </div>
          
          {report.ocr_confidence && (
            <div className={styles.summaryItem}>
              <label>{t('healthRecords.recordDetails.ocrConfidence')}</label>
              <span>{report.ocr_confidence.toFixed(1)}%</span>
            </div>
          )}
        </div>

        {report.metadata && (
          <>
            <h3>{t('healthRecords.recordDetails.patientAndLabInfo')}</h3>
            <div className={styles.metadataGrid}>
              {report.metadata.patient_name && (
                <div className={styles.metadataItem}>
                  <label>{t('healthRecords.recordDetails.patientName')}</label>
                  <span>{report.metadata.patient_name}</span>
                </div>
              )}
              {report.metadata.laboratory_name && (
                <div className={styles.metadataItem}>
                  <label>{t('healthRecords.recordDetails.laboratory')}</label>
                  <span>{report.metadata.laboratory_name}</span>
                </div>
              )}
              {report.metadata.doctor_name && (
                <div className={styles.metadataItem}>
                  <label>{t('healthRecords.recordDetails.doctor')}</label>
                  <span>{report.metadata.doctor_name}</span>
                </div>
              )}
              {report.metadata.report_id && (
                <div className={styles.metadataItem}>
                  <label>{t('healthRecords.recordDetails.reportId')}</label>
                  <span>{report.metadata.report_id}</span>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    );
  };

  const renderImportantValues = () => {
    if (!analysis || !analysis.findings) return null;

    const findings = analysis.findings;

    return (
      <div className={styles.section}>
        <h2>⚠️ {t('healthRecords.recordDetails.importantValues')}</h2>
        
        <div className={styles.findingsOverview}>
          <div className={styles.findingCard}>
            <div className={styles.findingNumber}>{findings.total_parameters}</div>
            <div className={styles.findingLabel}>{t('healthRecords.recordDetails.totalTests')}</div>
          </div>
          
          <div className={`${styles.findingCard} ${styles.findingNormal}`}>
            <div className={styles.findingNumber}>{findings.within_range_count}</div>
            <div className={styles.findingLabel}>{t('healthRecords.recordDetails.withinRange')}</div>
          </div>
          
          <div className={`${styles.findingCard} ${styles.findingAbnormal}`}>
            <div className={styles.findingNumber}>{findings.outside_range_count}</div>
            <div className={styles.findingLabel}>{t('healthRecords.recordDetails.outsideRange')}</div>
          </div>
          
          {findings.needs_attention_count > 0 && (
            <div className={`${styles.findingCard} ${styles.findingAttention}`}>
              <div className={styles.findingNumber}>{findings.needs_attention_count}</div>
              <div className={styles.findingLabel}>{t('healthRecords.recordDetails.needsAttention')}</div>
            </div>
          )}
        </div>

        {findings.needs_attention && findings.needs_attention.length > 0 && (
          <>
            <h3>{t('healthRecords.recordDetails.valuesRequiringConsultation')}</h3>
            <div className={styles.attentionList}>
              {findings.needs_attention.map((param, index) => (
                <div key={index} className={styles.attentionItem}>
                  <div className={styles.attentionHeader}>
                    <strong>{param.test_name}</strong>
                    <span className={`${styles.badge} ${getStatusColor(param.status_category)}`}>
                      {getStatusLabel(param.status_category)}
                    </span>
                  </div>
                  <div className={styles.attentionValue}>
                    {t('healthRecords.recordDetails.value')}: {param.value} {param.unit} 
                    {param.reference_range && ` (${t('healthRecords.recordDetails.reference')}: ${param.reference_range})`}
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    );
  };

  const renderValuesOutsideRange = () => {
    if (!analysis || !analysis.findings) return null;

    const outsideRange = analysis.findings.outside_range || [];

    if (outsideRange.length === 0) {
      return (
        <div className={styles.section}>
          <h2>✅ {t('healthRecords.recordDetails.valuesOutsideReferenceRange')}</h2>
          <div className={styles.goodNews}>
            <p>{t('healthRecords.recordDetails.greatNews')}</p>
          </div>
        </div>
      );
    }

    return (
      <div className={styles.section}>
        <h2>📊 {t('healthRecords.recordDetails.valuesOutsideReferenceRange')}</h2>
        
        <div className={styles.parametersTable}>
          <table>
            <thead>
              <tr>
                <th>{t('healthRecords.recordDetails.testName')}</th>
                <th>{t('healthRecords.recordDetails.yourValue')}</th>
                <th>{t('healthRecords.recordDetails.referenceRange')}</th>
                <th>{t('common.status')}</th>
                <th>{t('healthRecords.recordDetails.simpleExplanation')}</th>
              </tr>
            </thead>
            <tbody>
              {outsideRange.map((param, index) => (
                <tr key={index}>
                  <td><strong>{param.test_name}</strong></td>
                  <td>{param.value} {param.unit}</td>
                  <td>{param.reference_range || 'N/A'}</td>
                  <td>
                    <span className={`${styles.badge} ${getStatusColor(param.status_category)}`}>
                      {getStatusLabel(param.status_category)}
                    </span>
                  </td>
                  <td className={styles.explanation}>{param.simple_explanation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  };

  const renderAIExplanation = () => {
    if (!analysis || !analysis.ai_explanation) return null;

    return (
      <div className={styles.section}>
        <h2>🤖 {t('healthRecords.recordDetails.aiPoweredExplanation')}</h2>
        
        <div className={styles.aiExplanationBox}>
          <div className={styles.aiHeader}>
            <span className={styles.aiIcon}>💡</span>
            <span>{t('healthRecords.recordDetails.patientFriendlyInterpretation')}</span>
          </div>
          
          <div className={styles.aiContent}>
            {analysis.ai_explanation.split('\n\n').map((paragraph, index) => (
              <p key={index}>{paragraph}</p>
            ))}
          </div>
        </div>

        {analysis.disclaimer && (
          <div className={styles.disclaimer}>
            <strong>⚠️ {t('healthRecords.recordDetails.medicalDisclaimer')}:</strong>
            <p>{analysis.disclaimer}</p>
          </div>
        )}
      </div>
    );
  };

  const renderComparison = () => {
    if (comparisonLoading) {
      return (
        <div className={styles.section}>
          <h2>📈 {t('healthRecords.recordDetails.comparisonWithPrevious')}</h2>
          <div className={styles.loading}>{t('healthRecords.recordDetails.loadingComparison')}</div>
        </div>
      );
    }

    if (!comparison || !comparison.has_previous) {
      return (
        <div className={styles.section}>
          <h2>📈 {t('healthRecords.recordDetails.comparisonWithPrevious')}</h2>
          <div className={styles.infoBox}>
            <p>{t('healthRecords.recordDetails.noPreviousReports')}</p>
            <p>{t('healthRecords.recordDetails.uploadMoreReports')}</p>
          </div>
        </div>
      );
    }

    const comparisons = comparison.comparisons || [];
    const numericComparisons = comparisons.filter(c => c.is_numeric);

    return (
      <div className={styles.section}>
        <h2>📈 {t('healthRecords.recordDetails.comparisonWithPrevious')}</h2>
        
        <div className={styles.comparisonHeader}>
          <div className={styles.comparisonDates}>
            <div>
              <label>{t('healthRecords.recordDetails.previousReport')}:</label>
              <span>{formatDate(comparison.previous_report_date)}</span>
            </div>
            <div>
              <label>{t('healthRecords.recordDetails.currentReport')}:</label>
              <span>{formatDate(comparison.current_report_date)}</span>
            </div>
          </div>
          
          <div className={styles.comparisonStats}>
            <span>{comparison.matched_parameters} {t('healthRecords.recordDetails.parametersMatched')}</span>
            {comparison.new_parameters > 0 && (
              <span>{comparison.new_parameters} {t('healthRecords.recordDetails.newParameters')}</span>
            )}
          </div>
        </div>

        {comparison.comparison_insight && (
          <div className={styles.insightBox}>
            <strong>💡 {t('healthRecords.recordDetails.trendInsight')}:</strong>
            <p>{comparison.comparison_insight}</p>
          </div>
        )}

        {/* Visual Comparison Bars */}
        {numericComparisons.length > 0 && (
          <>
            <h3>📊 {t('healthRecords.recordDetails.visualComparison')}</h3>
            <div className={styles.visualComparison}>
              {numericComparisons.slice(0, 5).map((comp, index) => (
                <ComparisonBar
                  key={index}
                  testName={comp.test_name}
                  previous={comp.previous_value}
                  current={comp.current_value}
                  unit={comp.unit || ''}
                  referenceRange={comp.reference_range}
                  direction={comp.direction}
                />
              ))}
            </div>
            {numericComparisons.length > 5 && (
              <p className={styles.moreParameters}>
                + {numericComparisons.length - 5} {t('healthRecords.recordDetails.moreParametersBelow')}
              </p>
            )}
          </>
        )}

        <h3>📋 {t('healthRecords.recordDetails.detailedComparisonTable')}</h3>
        <div className={styles.changesTable}>
          <table>
            <thead>
              <tr>
                <th>{t('healthRecords.recordDetails.parameter')}</th>
                <th>{t('healthRecords.recordDetails.previous')}</th>
                <th>{t('healthRecords.recordDetails.current')}</th>
                <th>{t('healthRecords.recordDetails.change')}</th>
                <th>{t('common.status')}</th>
              </tr>
            </thead>
            <tbody>
              {comparisons.map((comp, index) => (
                <tr key={index} className={comp.status_changed ? styles.statusChanged : ''}>
                  <td><strong>{comp.test_name}</strong></td>
                  <td>
                    {comp.is_numeric 
                      ? `${comp.previous_value} ${comp.unit || ''}`.trim()
                      : comp.previous_value}
                  </td>
                  <td>
                    {comp.is_numeric
                      ? `${comp.current_value} ${comp.unit || ''}`.trim()
                      : comp.current_value}
                  </td>
                  <td>
                    {comp.is_numeric && comp.absolute_change !== 0 ? (
                      <span className={`${styles.changeIndicator} ${styles[comp.direction]}`}>
                        {comp.direction_symbol} {Math.abs(comp.absolute_change).toFixed(2)} {comp.unit || ''}
                        {comp.percentage_change && (
                          <span className={styles.percentage}>
                            ({Math.abs(comp.percentage_change).toFixed(1)}%)
                          </span>
                        )}
                      </span>
                    ) : (
                      <span className={styles.noChange}>{t('healthRecords.recordDetails.noChange')}</span>
                    )}
                  </td>
                  <td>
                    <div className={styles.statusComparison}>
                      <span className={`${styles.statusBadge} ${getStatusColor(comp.previous_status)}`}>
                        {comp.previous_status || 'N/A'}
                      </span>
                      →
                      <span className={`${styles.statusBadge} ${getStatusColor(comp.current_status)}`}>
                        {comp.current_status || 'N/A'}
                      </span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {comparison.disclaimer && (
          <div className={styles.comparisonDisclaimer}>
            <p><strong>{t('common.info')}:</strong> {comparison.disclaimer}</p>
          </div>
        )}
      </div>
    );
  };

  const renderAllParameters = () => {
    if (!analysis || !analysis.analyzed_parameters) return null;

    return (
      <div className={styles.section}>
        <h2>📋 {t('healthRecords.recordDetails.allTestParameters')}</h2>
        
        <div className={styles.parametersTable}>
          <table>
            <thead>
              <tr>
                <th>{t('healthRecords.recordDetails.testName')}</th>
                <th>{t('healthRecords.recordDetails.value')}</th>
                <th>{t('healthRecords.recordDetails.unit')}</th>
                <th>{t('healthRecords.recordDetails.referenceRange')}</th>
                <th>{t('common.status')}</th>
                <th>{t('healthRecords.recordDetails.explanation')}</th>
              </tr>
            </thead>
            <tbody>
              {analysis.analyzed_parameters.map((param, index) => (
                <tr key={index}>
                  <td><strong>{param.test_name}</strong></td>
                  <td>{param.value}</td>
                  <td>{param.unit || '-'}</td>
                  <td>{param.reference_range || 'N/A'}</td>
                  <td>
                    <span className={`${styles.badge} ${getStatusColor(param.status_category)}`}>
                      {getStatusLabel(param.status_category)}
                    </span>
                  </td>
                  <td className={styles.explanation}>
                    <div>{param.simple_explanation}</div>
                    {param.consultation_recommended && (
                      <div className={styles.consultationNote}>
                        ⚠️ {t('healthRecords.recordDetails.consultationRecommended')}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  };

  const renderReportView = () => {
    if (!report) return null;

    const isImage = report.mime_type?.startsWith('image/');
    const isPDF = report.mime_type === 'application/pdf';
    const displayUrl = reportFileBlob || reportFileUrl;

    return (
      <div className={styles.section}>
        <h2>📄 {t('healthRecords.recordDetails.originalReport')}</h2>
        
        <div className={styles.reportViewer}>
          {loadingFile && (
            <div className={styles.loadingFile}>{t('healthRecords.recordDetails.loadingReportFile')}</div>
          )}

          {!loadingFile && isImage && displayUrl && (
            <div className={styles.imageViewer}>
              <img 
                src={displayUrl} 
                alt={report.original_filename}
                className={styles.reportImage}
                onError={(e) => {
                  console.error('Image load error:', e);
                  setError(t('healthRecords.recordDetails.failedToLoadImage'));
                }}
              />
            </div>
          )}

          {!loadingFile && isPDF && displayUrl && (
            <div className={styles.pdfViewer}>
              <iframe
                src={displayUrl}
                title={report.original_filename}
                className={styles.pdfFrame}
                onError={(e) => {
                  console.error('PDF load error:', e);
                }}
              />
            </div>
          )}

          {!loadingFile && !displayUrl && (
            <div className={styles.errorBox}>
              <p>{t('healthRecords.recordDetails.unableToLoadFile')}</p>
            </div>
          )}

          {report.parameters && report.parameters.length > 0 && (
            <>
              <h3>{t('healthRecords.recordDetails.extractedParameters')}</h3>
              <div className={styles.extractedParams}>
                <table>
                  <thead>
                    <tr>
                      <th>{t('healthRecords.recordDetails.testName')}</th>
                      <th>{t('healthRecords.recordDetails.value')}</th>
                      <th>{t('healthRecords.recordDetails.unit')}</th>
                      <th>{t('healthRecords.recordDetails.referenceRange')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.parameters.map((param, index) => (
                      <tr key={index}>
                        <td>{param.test_name}</td>
                        <td>{param.value}</td>
                        <td>{param.unit || '-'}</td>
                        <td>{param.reference_range || 'N/A'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className={styles.reportDetails}>
        <div className={styles.loading}>{t('healthRecords.recordDetails.loadingReportDetails')}</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={styles.reportDetails}>
        <div className={styles.error}>
          {error}
          <button onClick={() => navigate('/health-records')} className={styles.backButton}>
            ← {t('healthRecords.recordDetails.backToHealthRecords')}
          </button>
        </div>
      </div>
    );
  }

  if (!report) {
    return (
      <div className={styles.reportDetails}>
        <div className={styles.error}>{t('healthRecords.recordDetails.reportNotFound')}</div>
      </div>
    );
  }

  return (
    <div className={styles.reportDetails}>
      <div className={styles.header}>
        <button onClick={() => navigate('/health-records')} className={styles.backButton}>
          ← {t('healthRecords.recordDetails.backToHealthRecords')}
        </button>
        <h1>{t('healthRecords.recordDetails.medicalReportAnalysis')}</h1>
        <p className={styles.filename}>{report.original_filename}</p>
      </div>

      {report.processing_status !== 'completed' && (
        <div className={styles.warningBox}>
          <p>⚠️ {t('healthRecords.recordDetails.reportBeingProcessed')}</p>
          <p>{t('healthRecords.recordDetails.processingStatusIs')}: <strong>{report.processing_status}</strong></p>
        </div>
      )}

      <div className={styles.tabs}>
        <button
          className={`${styles.tab} ${activeTab === 'view' ? styles.active : ''}`}
          onClick={() => setActiveTab('view')}
        >
          📄 {t('healthRecords.recordDetails.originalReport')}
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'summary' ? styles.active : ''}`}
          onClick={() => setActiveTab('summary')}
        >
          {t('healthRecords.recordDetails.summaryTab')}
        </button>
        {report.parameters && report.parameters.length > 0 && (
          <>
            <button
              className={`${styles.tab} ${activeTab === 'important' ? styles.active : ''}`}
              onClick={() => setActiveTab('important')}
            >
              {t('healthRecords.recordDetails.importantValuesTab')}
            </button>
            <button
              className={`${styles.tab} ${activeTab === 'ai' ? styles.active : ''}`}
              onClick={() => setActiveTab('ai')}
            >
              {t('healthRecords.recordDetails.aiExplanationTab')}
            </button>
            <button
              className={`${styles.tab} ${activeTab === 'all' ? styles.active : ''}`}
              onClick={() => setActiveTab('all')}
            >
              {t('healthRecords.recordDetails.allParametersTab')}
            </button>
          </>
        )}
      </div>

      <div className={styles.content}>
        {activeTab === 'view' && renderReportView()}
        {activeTab === 'summary' && renderSummary()}
        {activeTab === 'important' && renderImportantValues()}
        {activeTab === 'ai' && renderAIExplanation()}
        {activeTab === 'all' && renderAllParameters()}
      </div>

      <div className={styles.globalDisclaimer}>
        <h3>⚠️ {t('healthRecords.recordDetails.importantMedicalDisclaimer')}</h3>
        <p>{t('healthRecords.recordDetails.disclaimerText1')}</p>
        <ul>
          <li>{t('healthRecords.recordDetails.disclaimerBullet1')}</li>
          <li>{t('healthRecords.recordDetails.disclaimerBullet2')}</li>
          <li>{t('healthRecords.recordDetails.disclaimerBullet3')}</li>
          <li>{t('healthRecords.recordDetails.disclaimerBullet4')}</li>
        </ul>
      </div>
    </div>
  );
};

export default RecordDetails;
