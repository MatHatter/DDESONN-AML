# Scores at the same value enter the curve together. Supply a frozen threshold.
evaluate_binary <- function(y, score, threshold) {
  stopifnot(is.numeric(y), is.numeric(score), length(y) == length(score),
            all(y %in% 0:1), all(0:1 %in% y), all(is.finite(score)),
            all(score >= 0 & score <= 1), length(threshold) == 1L,
            is.numeric(threshold), is.finite(threshold), threshold >= 0, threshold <= 1)
  idx <- order(score, decreasing = TRUE)
  ends <- cumsum(rle(score[idx])$lengths)
  hits <- cumsum(y[idx])[ends]
  positives <- sum(y)
  negatives <- length(y) - positives
  recall <- c(0, hits / positives)
  precision <- c(1, hits / ends)
  fpr <- c(0, (ends - hits) / negatives)
  area <- function(x, z) sum(diff(x) * (head(z, -1) + tail(z, -1)) / 2)

  alert <- score >= threshold
  tp <- sum(alert & y == 1)
  fp <- sum(alert & y == 0)
  tn <- negatives - fp
  fn <- positives - tp
  c(tp = tp, fp = fp, tn = tn, fn = fn,
    precision = if (tp + fp) tp / (tp + fp) else NA_real_,
    recall = tp / positives, f1 = 2 * tp / (2 * tp + fp + fn),
    specificity = tn / negatives, false_positive_rate = fp / negatives,
    accuracy = (tp + tn) / length(y),
    average_precision = sum(diff(recall) * precision[-1]),
    pr_auc = area(recall, precision), roc_auc = area(fpr, recall))
}
