import React from 'react';
import styles from './TrendChart.module.css';

const TrendChart = ({ data, title, unit }) => {
  if (!data || data.length === 0) {
    return (
      <div className={styles.chartContainer}>
        <div className={styles.noData}>No data available for visualization</div>
      </div>
    );
  }

  // Find min and max values for scaling
  const values = data.map(d => d.value);
  const minValue = Math.min(...values);
  const maxValue = Math.max(...values);
  const range = maxValue - minValue || 1; // Avoid division by zero
  
  // Calculate scale with 10% padding
  const padding = range * 0.1;
  const scaledMin = minValue - padding;
  const scaledMax = maxValue + padding;
  const scaledRange = scaledMax - scaledMin;

  // Calculate positions for each data point
  const points = data.map((d, i) => ({
    ...d,
    x: (i / (data.length - 1)) * 100, // Percentage across width
    y: 100 - ((d.value - scaledMin) / scaledRange) * 100 // Percentage from bottom
  }));

  // Create SVG path for line
  const linePath = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x},${p.y}`)
    .join(' ');

  return (
    <div className={styles.chartContainer}>
      <div className={styles.chartHeader}>
        <h3>{title}</h3>
        {unit && <span className={styles.unit}>({unit})</span>}
      </div>
      
      <div className={styles.chart}>
        <svg
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
          className={styles.svg}
        >
          {/* Grid lines */}
          <line x1="0" y1="25" x2="100" y2="25" className={styles.gridLine} />
          <line x1="0" y1="50" x2="100" y2="50" className={styles.gridLine} />
          <line x1="0" y1="75" x2="100" y2="75" className={styles.gridLine} />
          
          {/* Trend line */}
          <polyline
            points={points.map(p => `${p.x},${p.y}`).join(' ')}
            className={styles.trendLine}
          />
          
          {/* Data points */}
          {points.map((p, i) => (
            <circle
              key={i}
              cx={p.x}
              cy={p.y}
              r="2"
              className={styles.dataPoint}
            />
          ))}
        </svg>
        
        {/* Y-axis labels */}
        <div className={styles.yAxis}>
          <span className={styles.yLabel}>{scaledMax.toFixed(1)}</span>
          <span className={styles.yLabel}>{((scaledMax + scaledMin) / 2).toFixed(1)}</span>
          <span className={styles.yLabel}>{scaledMin.toFixed(1)}</span>
        </div>
      </div>
      
      {/* X-axis labels (dates) */}
      <div className={styles.xAxis}>
        {data.map((d, i) => (
          <div key={i} className={styles.xLabel}>
            <span className={styles.date}>{d.date}</span>
            <span className={styles.value}>{d.value} {unit}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default TrendChart;
