import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';
import { userAPI } from '../../services/api';
import VoiceButton from '../../components/VoiceButton';
import styles from './Dashboard.module.css';

const Dashboard = () => {
  const { user } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [aiQuestion, setAiQuestion] = useState('');

  useEffect(() => {
    fetchDashboardData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fetchDashboardData = async () => {
    try {
      const response = await userAPI.getDashboard();
      setDashboardData(response.data);
      setLoading(false);
    } catch (error) {
      console.error('Failed to load dashboard:', error);
      setError(t('dashboard.failedToLoad'));
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: 'short', 
      day: 'numeric' 
    });
  };

  const handleAskQuestion = () => {
    if (aiQuestion.trim()) {
      navigate('/chat', { state: { initialMessage: aiQuestion } });
    } else {
      navigate('/chat');
    }
  };

  const handleQuickAction = (action) => {
    switch (action) {
      case 'scan':
        navigate('/health-records');
        break;
      case 'ask-ai':
        navigate('/chat');
        break;
      case 'add-medicine':
        navigate('/medicines');
        break;
      case 'find-healthcare':
        navigate('/healthcare');
        break;
      default:
        break;
    }
  };

  if (loading) {
    return (
      <div className={styles.dashboard}>
        <div className={styles.loading}>
          <div className={styles.spinner}></div>
          <p>{t('common.loading')}</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={styles.dashboard}>
        <div className={styles.error}>
          <span className={styles.errorIcon}>!</span>
          <span>{error}</span>
        </div>
      </div>
    );
  }

  const { user: userData, health_summary, medicines_overview, reports_overview, health_timeline } = dashboardData || {};
  const hasHealthProfile = health_summary?.has_profile;

  // Calculate alerts
  const alerts = [];
  if (medicines_overview?.missed_today > 0) {
    const count = medicines_overview.missed_today;
    alerts.push({
      type: 'warning',
      icon: '❌',
      message: `${count} ${count > 1 ? t('dashboard.medicinesMissedToday') : t('medicines.medicine')} ${t('dashboard.medicinesMissedToday').includes('missed') ? '' : 'missed today'}`,
      action: () => navigate('/medicines')
    });
  }
  if (medicines_overview?.next_reminder) {
    alerts.push({
      type: 'info',
      icon: '⏰',
      message: `${medicines_overview.next_reminder.medicine_name} ${t('dashboard.medicineDueAt')} ${medicines_overview.next_reminder.time}`,
      action: () => navigate('/medicines')
    });
  }
  if (reports_overview?.abnormal_values && reports_overview.abnormal_values.length > 0) {
    const count = reports_overview.abnormal_values.length;
    alerts.push({
      type: 'warning',
      icon: '!',
      message: `${count} ${count > 1 ? t('dashboard.testValuesOutsideNormal') : t('dashboard.testValueOutsideNormal')}`,
      action: () => navigate('/health-records')
    });
  }

  return (
    <div className={styles.dashboard}>
      {/* 1. Welcome Header */}
      <div className={styles.welcomeHeader}>
        <div className={styles.welcomeText}>
          <h1>{t('dashboard.welcomeBack')}, {userData?.name || user?.name}!</h1>
          <p className={styles.welcomeSubtext}>{t('dashboard.overview')}</p>
        </div>
        <div className={styles.dateDisplay}>
          <span className={styles.dateIcon}></span>
          <span>{new Date().toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}</span>
        </div>
      </div>

      {/* 2. Health Overview */}
      {hasHealthProfile ? (
        <div className={styles.section}>
          <h2 className={styles.sectionTitle}>{t('dashboard.healthOverview')}</h2>
          <div className={styles.healthOverviewGrid}>
            {health_summary?.age && (
              <div className={styles.overviewCard}>
                <div className={styles.overviewIcon}>A</div>
                <div className={styles.overviewContent}>
                  <div className={styles.overviewLabel}>{t('profile.age')}</div>
                  <div className={styles.overviewValue}>{health_summary.age} {t('profile.years')}</div>
                </div>
              </div>
            )}

            {health_summary?.weight && (
              <div className={styles.overviewCard}>
                <div className={styles.overviewIcon}>W</div>
                <div className={styles.overviewContent}>
                  <div className={styles.overviewLabel}>{t('profile.weight')}</div>
                  <div className={styles.overviewValue}>{health_summary.weight} {t('profile.kg')}</div>
                </div>
              </div>
            )}

            {health_summary?.bmi && (
              <div className={styles.overviewCard}>
                <div className={styles.overviewIcon}>B</div>
                <div className={styles.overviewContent}>
                  <div className={styles.overviewLabel}>{t('profile.bmi')}</div>
                  <div className={styles.overviewValue}>{health_summary.bmi}</div>
                  <div className={`${styles.bmiCategory} ${styles[health_summary.bmi_category?.toLowerCase()?.replace(' ', '')]}`}>
                    {health_summary.bmi_category}
                  </div>
                </div>
              </div>
            )}

            {health_summary?.blood_group && (
              <div className={styles.overviewCard}>
                <div className={styles.overviewIcon}>🩸</div>
                <div className={styles.overviewContent}>
                  <div className={styles.overviewLabel}>{t('profile.bloodGroup')}</div>
                  <div className={styles.overviewValue}>{health_summary.blood_group}</div>
                </div>
              </div>
            )}

            {health_summary?.height && (
              <div className={styles.overviewCard}>
                <div className={styles.overviewIcon}>H</div>
                <div className={styles.overviewContent}>
                  <div className={styles.overviewLabel}>{t('profile.height')}</div>
                  <div className={styles.overviewValue}>{health_summary.height} {t('profile.cm')}</div>
                </div>
              </div>
            )}

            {health_summary?.existing_conditions && health_summary.existing_conditions.length > 0 && (
              <div className={`${styles.overviewCard} ${styles.conditionsCard}`}>
                <div className={styles.overviewIcon}>C</div>
                <div className={styles.overviewContent}>
                  <div className={styles.overviewLabel}>{t('profile.chronicConditions')}</div>
                  <div className={styles.conditionsList}>
                    {health_summary.existing_conditions.slice(0, 2).map((condition, idx) => (
                      <span key={idx} className={styles.conditionTag}>{condition}</span>
                    ))}
                    {health_summary.existing_conditions.length > 2 && (
                      <span className={styles.conditionTag}>+{health_summary.existing_conditions.length - 2} {t('common.more')}</span>
                    )}
                  </div>
                </div>
              </div>
            )}

            {health_summary?.allergies && health_summary.allergies.length > 0 && (
              <div className={`${styles.overviewCard} ${styles.allergiesCard}`}>
                <div className={styles.overviewIcon}>A</div>
                <div className={styles.overviewContent}>
                  <div className={styles.overviewLabel}>{t('profile.allergies')}</div>
                  <div className={styles.allergiesList}>
                    {health_summary.allergies.slice(0, 2).map((allergy, idx) => (
                      <span key={idx} className={styles.allergyTag}>{allergy}</span>
                    ))}
                    {health_summary.allergies.length > 2 && (
                      <span className={styles.allergyTag}>+{health_summary.allergies.length - 2} {t('common.more')}</span>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className={styles.noProfileBanner}>
          <div className={styles.bannerIcon}>i</div>
          <div className={styles.bannerContent}>
            <h3>{t('dashboard.completeHealthProfile')}</h3>
            <p>{t('dashboard.completeHealthProfileDesc')}</p>
            <Link to="/profile" className={styles.createProfileBtn}>
              {t('dashboard.createProfileNow')}
            </Link>
          </div>
        </div>
      )}

      {/* 3. Alerts & Reminders */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>{t('dashboard.alertsAndReminders')}</h2>
        {alerts.length > 0 ? (
          <div className={styles.alertsGrid}>
            {alerts.map((alert, idx) => (
              <div 
                key={idx} 
                className={`${styles.alertCard} ${styles[alert.type]}`}
                onClick={alert.action}
                style={{ cursor: 'pointer' }}
              >
                <span className={styles.alertIcon}>{alert.icon}</span>
                <span className={styles.alertMessage}>{alert.message}</span>
                <span className={styles.alertArrow}>→</span>
              </div>
            ))}
          </div>
        ) : (
          <div className={styles.noAlerts}>
            <span className={styles.noAlertsIcon}>✅</span>
            <span>{t('dashboard.noAlerts')}</span>
          </div>
        )}
      </div>

      {/* 4. AI Health Assistant */}
      <div className={styles.section}>
        <div className={styles.aiAssistantWidget}>
          <div className={styles.aiHeader}>
            <h3>{t('dashboard.aiAssistant')}</h3>
            <p>{t('dashboard.aiAssistantHelp')}</p>
          </div>
          <div className={styles.aiInputContainer}>
            <input
              type="text"
              placeholder={t('dashboard.askQuestionPlaceholder')}
              value={aiQuestion}
              onChange={(e) => setAiQuestion(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleAskQuestion()}
              className={styles.aiInput}
            />
            <button onClick={handleAskQuestion} className={styles.askBtn}>
              {t('dashboard.askButton')}
            </button>
            <VoiceButton className={styles.voiceBtn} />
          </div>
          <Link to="/chat" className={styles.fullChatLink}>
            {t('dashboard.openFullAIAssistant')}
          </Link>
        </div>
      </div>

      {/* 5. Recent Health Records */}
      {reports_overview && reports_overview.recent_reports && reports_overview.recent_reports.length > 0 && (
        <div className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.sectionTitle}>{t('dashboard.recentReports')}</h2>
            <Link to="/health-records" className={styles.viewAllLink}>{t('common.viewAll')} →</Link>
          </div>
          <div className={styles.recordsGrid}>
            {reports_overview.recent_reports.slice(0, 3).map((record, idx) => (
              <div key={idx} className={styles.recordCard}>
                <div className={styles.recordHeader}>
                  <span className={styles.recordType}>
                    {record.report_type?.replace('_', ' ')}
                  </span>
                  <span className={styles.recordDate}>{formatDate(record.report_date || record.uploaded_at)}</span>
                </div>
                {record.parameters && record.parameters.length > 0 && (
                  <div className={styles.recordDetails}>
                    <div className={styles.recordParameter}>
                      <strong>{record.parameters[0].test_name}:</strong> {record.parameters[0].value} {record.parameters[0].unit}
                    </div>
                    {record.parameters.length > 1 && (
                      <div className={styles.recordMeta}>
                        +{record.parameters.length - 1} {t('dashboard.moreParameters')}
                      </div>
                    )}
                  </div>
                )}
                <button 
                  onClick={() => navigate(`/health-records/${record.id}`)}
                  className={styles.viewRecordBtn}
                >
                  {t('dashboard.viewRecord')}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 6. Health Trends */}
      {reports_overview && reports_overview.recent_reports && reports_overview.recent_reports.length >= 1 && (
        <div className={styles.section}>
          <h2 className={styles.sectionTitle}>{t('dashboard.healthTrends')}</h2>
          <div className={styles.trendsContainer}>
            {(() => {
              // ── Helper: parse "lo – hi" or "lo - hi" reference range string ──
              const parseRefRange = (refStr) => {
                if (!refStr) return null;
                // Remove commas and keep only numbers, dots, hyphens/dashes, and spaces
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

              // ── Helper: build chart points using reference range for Y axis ──
              const buildPts = (sortedData, chartW, chartH) => {
                if (!sortedData || sortedData.length === 0) return [];
                
                // Determine Y axis bounds: prefer reference range, else data range + padding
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
                  // No valid reference range, use data range with 25% padding
                  const range = dataMax - dataMin;
                  const padding = range > 0 ? range * 0.25 : Math.abs(dataMax) * 0.2 || 1;
                  axisLo = dataMin - padding;
                  axisHi = dataMax + padding;
                }
                
                // Ensure we have a valid range
                if (axisLo >= axisHi) {
                  const mid = (axisLo + axisHi) / 2;
                  axisLo = mid - 1;
                  axisHi = mid + 1;
                }
                
                const axisRange = axisHi - axisLo;
                const PAD = 6; // px top/bottom padding inside SVG

                return sortedData.map((d, i) => {
                  const x = sortedData.length === 1
                    ? chartW / 2
                    : (i / (sortedData.length - 1)) * chartW;
                  // Y: higher value = lower y coordinate (SVG top=0)
                  const normalizedValue = (d.value - axisLo) / axisRange;
                  const y = PAD + (1 - normalizedValue) * (chartH - 2 * PAD);
                  return { x, y, d, refParsed, axisLo, axisHi };
                });
              };

              // ── Collect all parameters across all reports ──
              const parameterTrends = {};
              reports_overview.recent_reports.forEach(report => {
                if (report.parameters && Array.isArray(report.parameters)) {
                  report.parameters.forEach(param => {
                    const numVal = parseFloat(String(param.value).replace(/,/g, ''));
                    if (isNaN(numVal)) return;
                    const key = param.test_name;
                    if (!parameterTrends[key]) parameterTrends[key] = [];
                    parameterTrends[key].push({
                      date: report.report_date || report.uploaded_at,
                      value: numVal,
                      unit: param.unit || '',
                      status: param.status || 'normal',
                      reference_range: param.reference_range || ''
                    });
                  });
                }
              });

              // ALL parameters with at least 1 reading, most readings first
              const trendableParams = Object.entries(parameterTrends)
                .filter(([, v]) => v.length >= 1)
                .sort((a, b) => b[1].length - a[1].length);

              if (trendableParams.length === 0) {
                return (
                  <div className={styles.trendsPlaceholder}>
                    <div style={{ textAlign: 'center', padding: '2rem', color: '#6b7280' }}>
                      <p>Upload processed medical reports to see health trends here.</p>
                    </div>
                  </div>
                );
              }

              const chartH = 68;
              const chartW = 220;

              return (
                <div className={styles.trendsGrid}>
                  {trendableParams.map(([paramName, dataPoints]) => {
                    const sortedData = [...dataPoints].sort(
                      (a, b) => new Date(a.date) - new Date(b.date)
                    );
                    const latest = sortedData[sortedData.length - 1];

                    // Trend direction and percentage change
                    let trend = 'stable', changeLabel = '';
                    if (sortedData.length >= 2) {
                      const prev = sortedData[sortedData.length - 2].value;
                      const curr = latest.value;
                      const diff = curr - prev;
                      
                      // Calculate percentage change properly
                      let pct = 0;
                      if (prev !== 0) {
                        pct = Math.abs((diff / prev) * 100);
                      } else if (curr !== 0) {
                        pct = 100; // Changed from 0 to non-zero
                      }
                      
                      // Set trend direction
                      if (Math.abs(diff) < 0.01) {
                        trend = 'stable';
                        changeLabel = '→ No change';
                      } else {
                        trend = diff > 0 ? 'up' : 'down';
                        changeLabel = `${diff > 0 ? '↑' : '↓'} ${pct.toFixed(1)}%`;
                      }
                    }

                    const statusColor = latest.status === 'high' ? '#ef4444'
                      : latest.status === 'low' ? '#f59e0b' : '#10b981';
                    const lineColor = latest.status === 'high' ? '#ef4444'
                      : latest.status === 'low' ? '#f59e0b' : '#10b981';

                    // Build points with correct reference-range-based scaling
                    const pts = buildPts(sortedData, chartW, chartH);
                    const refParsed = pts[0]?.refParsed;

                    return (
                      <div key={paramName} className={styles.trendCard}>
                        {/* Header */}
                        <div className={styles.trendHeader}>
                          <h4 title={paramName} style={{ fontSize: '0.82rem' }}>
                            {paramName.length > 22 ? paramName.slice(0, 20) + '…' : paramName}
                          </h4>
                          {changeLabel && (
                            <span className={styles.trendBadge} style={{
                              backgroundColor: trend === 'up' ? '#fef3c7' : trend === 'down' ? '#d1fae5' : '#f3f4f6',
                              color: trend === 'up' ? '#d97706' : trend === 'down' ? '#059669' : '#6b7280'
                            }}>
                              {changeLabel}
                            </span>
                          )}
                        </div>

                        {/* Current value */}
                        <div className={styles.trendValue}>
                          <span className={styles.currentValue} style={{ color: statusColor }}>
                            {latest.value}
                          </span>
                          <span className={styles.unit}>{latest.unit}</span>
                          {latest.status && latest.status !== 'normal' && (
                            <span style={{
                              marginLeft: '6px', fontSize: '0.68rem', fontWeight: 700,
                              textTransform: 'uppercase', color: statusColor,
                              background: latest.status === 'high' ? '#fee2e2' : '#fef3c7',
                              padding: '2px 5px', borderRadius: '4px'
                            }}>
                              {latest.status}
                            </span>
                          )}
                        </div>

                        {/* SVG chart – Y axis anchored to reference range */}
                        <svg viewBox={`0 0 ${chartW} ${chartH}`}
                          style={{ display: 'block', width: '100%', height: `${chartH}px` }}>

                          {/* Reference range band */}
                          {refParsed && pts.length > 0 && (() => {
                            const axisLo = pts[0].axisLo;
                            const axisHi = pts[0].axisHi;
                            const axisRange = axisHi - axisLo;
                            const PAD = 6;
                            
                            // Calculate Y positions for reference range boundaries
                            const bandTop = PAD + (1 - (refParsed.hi - axisLo) / axisRange) * (chartH - 2 * PAD);
                            const bandBot = PAD + (1 - (refParsed.lo - axisLo) / axisRange) * (chartH - 2 * PAD);
                            
                            // Ensure band is visible and has positive height
                            if (bandBot > bandTop && bandTop >= 0 && bandBot <= chartH) {
                              return (
                                <rect x="0" y={bandTop} width={chartW} height={bandBot - bandTop}
                                  fill="#d1fae5" fillOpacity="0.45" />
                              );
                            }
                            return null;
                          })()}

                          {/* Midline */}
                          <line x1="0" y1={chartH / 2} x2={chartW} y2={chartH / 2}
                            stroke="#e5e7eb" strokeWidth="1" strokeDasharray="4 3" />

                          {/* Line for 2+ points */}
                          {sortedData.length >= 2 && (
                            <polyline
                              points={pts.map(p => `${p.x},${p.y}`).join(' ')}
                              fill="none" stroke={lineColor} strokeWidth="2"
                              strokeLinecap="round" strokeLinejoin="round"
                            />
                          )}

                          {/* Dots */}
                          {pts.map((p, i) => (
                            <circle key={i} cx={p.x} cy={p.y}
                              r={i === pts.length - 1 ? 5 : 3}
                              fill={p.d.status === 'high' ? '#ef4444' : p.d.status === 'low' ? '#f59e0b' : '#10b981'}
                              stroke="#fff" strokeWidth="1.5"
                            />
                          ))}
                        </svg>

                        {/* Footer */}
                        <div className={styles.trendFooter}>
                          <span className={styles.dataPoints}>
                            {sortedData.length} {sortedData.length === 1 ? 'reading' : 'readings'}
                          </span>
                          <span className={styles.dateRange}>
                            {sortedData.length === 1
                              ? formatDate(sortedData[0].date)
                              : `${formatDate(sortedData[0].date)} – ${formatDate(sortedData[sortedData.length - 1].date)}`}
                          </span>
                        </div>

                        {latest.reference_range && (
                          <div className={styles.referenceRange}>
                            Normal: {latest.reference_range}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              );
            })()}
          </div>
        </div>
      )}

      {/* 7. Recent Health Activity */}
      {health_timeline && health_timeline.length > 0 && (
        <div className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.sectionTitle}>{t('dashboard.recentActivity')}</h2>
            <Link to="/health-records" className={styles.viewAllLink}>{t('dashboard.viewFullTimeline')} →</Link>
          </div>
          <div className={styles.activityList}>
            {health_timeline.slice(0, 5).map((event, idx) => (
              <div key={idx} className={styles.activityItem}>
                <div className={styles.activityIcon}>
                  {event.type === 'report' ? 'R' : event.type === 'medicine' ? 'M' : 'E'}
                </div>
                <div className={styles.activityContent}>
                  <div className={styles.activityTitle}>{event.title}</div>
                  <div className={styles.activityDescription}>{event.description}</div>
                </div>
                <div className={styles.activityDate}>{formatDate(event.date)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 8. Quick Actions */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}>⚡ {t('dashboard.quickActions')}</h2>
        <div className={styles.quickActionsGrid}>
          <button 
            className={styles.quickActionBtn}
            onClick={() => handleQuickAction('scan')}
          >
            <span className={styles.actionIcon}>↑</span>
            <span className={styles.actionLabel}>{t('dashboard.scanReport')}</span>
          </button>
          <button 
            className={styles.quickActionBtn}
            onClick={() => handleQuickAction('ask-ai')}
          >
            <span className={styles.actionIcon}>AI</span>
            <span className={styles.actionLabel}>{t('dashboard.askAI')}</span>
          </button>
          <button 
            className={styles.quickActionBtn}
            onClick={() => handleQuickAction('add-medicine')}
          >
            <span className={styles.actionIcon}>+</span>
            <span className={styles.actionLabel}>{t('dashboard.addMedicine')}</span>
          </button>
          <button 
            className={styles.quickActionBtn}
            onClick={() => handleQuickAction('find-healthcare')}
          >
            <span className={styles.actionIcon}>→</span>
            <span className={styles.actionLabel}>{t('dashboard.findHealthcare')}</span>
          </button>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
