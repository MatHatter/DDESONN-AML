source("R/payment_metrics.R")
y <- read_matrix("valid.meta",482773,3)[,3]
stopifnot(sum(y)==539)
jobs <- expand.grid(key=c(base,unique(grid$key)),method=methods,stringsAsFactors=FALSE)
assess <- function(i) {
  job <- jobs[i,]
  scores <- predictions(job$key,job$method,"valid",length(y))
  results <- list()
  for (seed in colnames(scores)) {
    s <- scores[,seed]
    cuts <- c(f1=threshold_f1(y,s),floor70=precision_floor(y,s))
    for (rule in names(cuts)) {
      threshold <- unname(cuts[rule])
      if (is.na(threshold)) next
      results[[length(results)+1]] <- data.frame(job,seed,rule,threshold,t(evaluate_binary(y,s,threshold)))
    }
  }
  do.call(rbind,results)
}
parts <- parallel::mclapply(seq_len(nrow(jobs)),assess,mc.cores=3)
stopifnot(all(vapply(parts,is.data.frame,logical(1))))
v <- do.call(rbind,parts)
v$chosen <- FALSE
for (m in methods) {
  eligible <- which(v$method==m & v$seed=="ensemble" & v$rule=="floor70")
  stopifnot(length(eligible)>0)
  ranked <- order(-v$recall[eligible],-v$precision[eligible],-v$average_precision[eligible])
  v$chosen[eligible[ranked[1]]] <- TRUE
}
# Evaluate both frameworks at each winner and the fixed original recipe.
keys <- unique(c(base,grid$key[1],v$key[v$chosen]))
writeLines(keys,file.path(out,"test_keys.txt"))
saveRDS(v,file.path(out,"validation.rds"))
write.csv(v,"benchmark/payment_validation.csv",row.names=FALSE)
print(subset(v,seed=="ensemble" & rule=="floor70",
             select=c(method,key,precision,recall,average_precision,chosen)))
