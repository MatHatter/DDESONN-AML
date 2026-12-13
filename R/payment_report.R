source("R/payment_metrics.R")
v <- readRDS(file.path(out,"validation.rds"))
keys <- readLines(file.path(out,"test_keys.txt"))
test <- read_matrix("test.meta",863900,3)
stopifnot(sum(test[,3])==1611)
windows <- list(full=rep(TRUE,nrow(test)),sep9_10=test[,2]<=10,sep11_18=test[,2]>10)
jobs <- expand.grid(key=keys,method=methods,stringsAsFactors=FALSE)
assess <- function(i) {
  job <- jobs[i,]
  scores <- predictions(job$key,job$method,"test",nrow(test))
  cuts <- v[v$key==job$key & v$method==job$method,]
  results <- list()
  for (j in seq_len(nrow(cuts))) {
    row <- cuts[j,c("key","method","seed","rule","threshold","chosen")]
    for (window in names(windows)) {
      keep <- windows[[window]]
      m <- evaluate_binary(test[keep,3],scores[keep,row$seed],row$threshold)
      results[[length(results)+1]] <- data.frame(row,window,t(m))
    }
  }
  do.call(rbind,results)
}
parts <- parallel::mclapply(seq_len(nrow(jobs)),assess,mc.cores=3)
stopifnot(all(vapply(parts,is.data.frame,logical(1))))
d <- do.call(rbind,parts)
write.csv(d,"benchmark/payment_test.csv",row.names=FALSE)
print(subset(d,seed=="ensemble" & window=="full",select=c(method,key,rule,tp,fp,precision,recall,f1,chosen)))
