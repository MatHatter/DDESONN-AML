source("artifacts/stack/metrics.R")
tag <- commandArgs(TRUE)[1]
stopifnot(tag %in% c("valid","test"),length(cols)==98)
n <- if(tag=="valid") 482773 else 863900
y <- read_matrix(paste0(tag,".meta"),n,3)[,3]
stopifnot(sum(y)==if(tag=="valid") 539 else 1611)
jobs <- expand.grid(key=unique(grid$key),method=methods,stringsAsFactors=FALSE)
if (tag=="test") {
  locked <- readRDS(file.path(out,"locked.rds"))
  stopifnot(identical(jobs$key,locked$key),identical(jobs$method,locked$method))
}
results <- do.call(rbind,lapply(seq_len(nrow(jobs)),function(i) {
  job <- jobs[i,]
  scores <- predictions(job$key,job$method,tag,n)[,"ensemble"]
  cut <- if(tag=="valid") precision_floor(y,scores) else locked$threshold[i]
  if (is.na(cut)) {
    values <- evaluate_binary(y,scores,1)
    values[c("tp","fp","precision","recall","f1","specificity","false_positive_rate")] <-
      c(0,0,NA,0,0,1,0)
    values[c("tn","fn","accuracy")] <- c(sum(y==0),sum(y),mean(y==0))
  } else {
    values <- evaluate_binary(y,scores,cut)
  }
  data.frame(job,threshold=cut,t(values))
}))
if (tag=="valid") saveRDS(results,file.path(out,"locked.rds"))
write.csv(results,file.path("research/stack",paste0("stack-",tag,".csv")),row.names=FALSE)
print(results)
