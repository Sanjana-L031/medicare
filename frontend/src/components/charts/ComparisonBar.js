import React from 'react';
import styles from './ComparisonBar.module.css';

const ComparisonBar = ({ testName, previous, current, unit, referenceRange, direction }) => {
  // Parse reference range to get min and max
  let minRef = null;
  let maxRef = null;
  
  if (referenceRange) {
    const rangeMatch = referenceRange.match(/(\d+\.?\d*)\s*-\s*(\d+\.?\d*)/);
    if (rangeMatch) {
      minRef = parseFloat(rangeMatch[1]);
      maxRef = parseFloat(rangeMatch[2]);
    }
  }

  // Determine scale
  const values = [previous, current];
  if (minRef !== null) values.push(minRef);
  if (maxRef !== null) values.push(maxRef);
  
  const minValue = Math.min(...values);
  const maxValue = Math.max(...values);
  const range = maxValue - minValue || 1;
  const padding = range * 0.1;
  const scaledMin = minValue - padding;
  const scaledMax = maxValue + padding;
  const scaledRange = scaledMax - scaledMin;

  // Calculate positions (0-100%)
  const previousPos = ((previous - scaledMin) / scaledRange) * 100;
  const currentPos = ((current - scaledMin) / scaledRange) * 100;
  const minRefPos = minRef !== null ? ((minRef - scaledMin) / scaledRange) * 100 : null;
  const maxRefPos = maxRef !== null ? ((maxRef - scaledMin) / scaledRange) * 100 : null;

  // Determine if values are in range
  const previousInRange = minRef !== null && maxRef !== null ? 
    (previous >= minRef && previous <= maxRef) : null;
  const currentInRange = minRef !== null && maxRef !== null ? 
    (current >= minRef && current <= maxRef) : null;

  // Calculate change
  const change = current - previous;
  const percentChange = previous !== 0 ? (change / Math.abs(previous)) * 100 : null;

  return (
    <div className={styles.comparisonBar}>
      <div className={styles.header}>
        <h4>{testName}</h4>
        <span className={styles.unit}>{unit}</span>
      </div>

      <div className={styles.barContainer}>
        {/* Reference range background */}
        {minRefPos !== null && maxRefPos !== null && (
          <div
            className={styles.referenceRange}
            style={{
              left: `${minRefPos}%`,
              width: `${maxRefPos - minRefPos}%`
            }}
          />
        )}

        {/* Previous value marker */}
        <div
          className={`${styles.marker} ${styles.previous}`}
          style={{ left: `${previousPos}%` }}
          title={`Previous: ${previous} ${unit}`}
        >
          <div className={`${styles.dot} ${previousInRange === false ? styles.outOfRange : ''}`} />
          <div className={styles.label}>
            <span className={styles.labelText}>Prev</span>
            <span className={styles.labelValue}>{previous}</span>
          </div>
        </div>

        {/* Current value marker */}
        <div
          className={`${styles.marker} ${styles.current}`}
          style={{ left: `${currentPos}%` }}
          title={`Current: ${current} ${unit}`}
        >
          <div className={`${styles.dot} ${currentInRange === false ? styles.outOfRange : ''}`} />
          <div className={styles.label}>
            <span className={styles.labelText}>Current</span>
            <span className={styles.labelValue}>{current}</span>
          </div>
        </div>

        {/* Connection line */}
        <div
          className={`${styles.connection} ${styles[direction]}`}
          style={{
            left: `${Math.min(previousPos, currentPos)}%`,
            width: `${Math.abs(currentPos - previousPos)}%`
          }}
        />

        {/* Scale markers */}
        <div className={styles.scale}>
          <span style={{ left: '0%' }}>{scaledMin.toFixed(1)}</span>
          <span style={{ left: '50%' }}>{((scaledMin + scaledMax) / 2).toFixed(1)}</span>
          <span style={{ left: '100%' }}>{scaledMax.toFixed(1)}</span>
        </div>
      </div>

      <div className={styles.changeInfo}>
        <span className={`${styles.changeValue} ${styles[direction]}`}>
          {direction === 'increased' && '↑'}
          {direction === 'decreased' && '↓'}
          {direction === 'unchanged' && '→'}
          {' '}
          {Math.abs(change).toFixed(2)} {unit}
        </span>
        {percentChange !== null && (
          <span className={styles.percentChange}>
            ({Math.abs(percentChange).toFixed(1)}%)
          </span>
        )}
        {referenceRange && (
          <span className={styles.reference}>
            Reference: {referenceRange}
          </span>
        )}
      </div>
    </div>
  );
};

export default ComparisonBar;
