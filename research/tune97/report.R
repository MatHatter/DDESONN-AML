source("artifacts/tune97/metrics.R")
control <- "h24-r0.125-e64"
stopifnot(length(cols)==97, nrow(grid)==24)
tag <- commandArgs(TRUE)[1]
valid <- tag=="valid"
n <- if(valid) 482773 else 863900
y <- read_matrix(paste0(tag,".meta"),n,3)[,3]
stopifnot(sum(y)==if(valid) 539 else 1611)
if (valid) {
  jobs <- expand.grid(key=c(control,unique(grid$key)),method=methods,stringsAsFactors=FALSE)
} else {
  locked <- readRDS(file.path(out,"selection.rds"))
  jobs <- locked[locked$key %in% c(control,locked$key[locked$selected]),]
}
evaluate <- function(i) {
  job <- jobs[i,]
  p <- predictions(job$key,job$method,tag,n)[,"ensemble"]
  cut <- if(valid) precision_floor(y,p) else job$threshold
  stopifnot(is.finite(cut))
  data.frame(job[c("key","method")],threshold=cut,t(evaluate_binary(y,p,cut)))
}
results <- do.call(rbind,lapply(seq_len(nrow(jobs)),evaluate))
if(valid) {
  stopifnot(all(results$precision>=.70))
  results$selected <- FALSE
  for (m in methods) {
    ids <- which(results$method==m)
    x <- results[ids,]
    best <- order(-x$recall,-x$precision,-x$average_precision)[1]
    results$selected[ids[best]] <- TRUE
  }
  saveRDS(results,file.path(out,"selection.rds"))
  writeLines(setdiff(results$key[results$selected],control),file.path(out,"test_keys.txt"))
} else {
  results$selected <- jobs$selected
}
name <- if(valid) "validation.csv" else "test.csv"
original <- read.csv(file.path("research/subsets",name))
for (m in methods) {
  a <- original[original$method==m & original$mask==7,]
  b <- results[results$method==m & results$key==control,]
  for(k in setdiff(intersect(names(a),names(b)),"selected"))
    stopifnot(isTRUE(all.equal(a[[k]],b[[k]],tolerance=1e-10)))
}
write.csv(results,file.path("research/tune97",name),row.names=FALSE)
print(results[results$selected|results$key==control,c("key","method","precision","recall","f1","selected")])
