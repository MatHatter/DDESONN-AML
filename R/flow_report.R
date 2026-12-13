source("R/flow_inputs.R")
models <- lapply(1:7,function(i) readRDS(file.path(folder,paste0("fit",i,".rds"))))
grid <- do.call(rbind,lapply(models,function(m) m$row))
write.csv(grid,"benchmark/flow_validation.csv",row.names=FALSE)
eligible <- which(grid$seed==42)
selected <- eligible[order(-grid$average_precision[eligible],grid$epoch[eligible])[1]]
message("Selected epoch ",grid$epoch[selected])
# Preserve the fixed 128-epoch comparison regardless of validation selection.
original$row <- data.frame(seed=42L,flow=FALSE,original$row[c("epoch","threshold",
                           names(evaluate_binary(0:1,0:1,0.5)))])
models <- c(list(original),models[unique(c(1:5,selected))])
test <- load_flow("test",863900)
windows <- list(full=rep(TRUE,nrow(test)),sep9_10=test[,"d"]<=10,sep11_18=test[,"d"]>10)
report <- function(m) {
  s <- replay(m,test)
  stopifnot(length(s)==nrow(test))
  row <- m$row
  writeBin(s,file.path(folder,sprintf("scores-%d-%s-%d.bin",row$seed,row$flow,row$epoch)),
           endian="little")
  rbind(data.frame(window="validation",row),
        do.call(rbind,lapply(names(windows),function(k) {
          i <- windows[[k]]
          data.frame(window=k,row[1:4],t(evaluate_binary(test[i,"y"],s[i],row$threshold)))
        })))
}
result <- do.call(rbind,lapply(models,report))
write.csv(result,"benchmark/flow_metrics.csv",row.names=FALSE)
metrics <- names(result)[6:ncol(result)]
delta <- subset(result,flow)
for (i in seq_len(nrow(delta))) {
  ref <- subset(result,!flow & seed==delta$seed[i] & window==delta$window[i])
  stopifnot(nrow(ref)==1)
  delta[i,metrics] <- delta[i,metrics]-ref[,metrics]
}
write.csv(delta[,c("window","seed","epoch",metrics)],"benchmark/flow_delta.csv",row.names=FALSE)
print(subset(delta,window=="full",select=c(seed,epoch,precision,recall,f1,average_precision)))
# Summarize seed variation at matched training budgets only.
summaries <- lapply(c("validation","full","sep9_10","sep11_18"),function(k) {
  a <- subset(result,window==k & epoch==128 & !flow)
  b <- subset(result,window==k & epoch==128 & flow)
  a <- a[order(a$seed),metrics]
  b <- b[order(b$seed),metrics]
  stopifnot(nrow(a)==3,nrow(b)==3)
  data.frame(window=k,metric=metrics,original=colMeans(a),enhanced=colMeans(b),
             mean_change=colMeans(b-a),sd_change=sapply(b-a,sd))
})
write.csv(do.call(rbind,summaries),"benchmark/flow_summary.csv",row.names=FALSE)
