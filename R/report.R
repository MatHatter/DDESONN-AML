source("R/inputs.R")
out <- "artifacts/grid"
paths <- list.files(out,"^v[1-8]-[0-9.-]+[.]csv$",full.names=TRUE)
curve <- do.call(rbind,lapply(paths,read.csv))
stopifnot(nrow(curve)==56L, all(table(curve$config)==7L))
models <- lapply(1:8,function(j) readRDS(file.path(out,paste0(j,".rds"))))
for (m in models) {
  a <- subset(curve,config==m$row$config)
  stopifnot(m$row$epoch==min(a$epoch[a$average_precision==max(a$average_precision)]))
}
winner <- which.max(sapply(models,function(m) m$row$average_precision))
message("Validation winner ",winner)
test <- read_split("test",863900)
valid <- read_split("valid",482773)
acts <- list(relu,sigmoid)
report <- function(j) {
  m <- models[[j]]
  net <- ddesonn_model(length(m$cols),1L,hidden_sizes=12L)$ensemble[[1]]
  net$weights <- m$w
  net$biases <- m$b
  predict_split <- function(z) score(net,scale(z[,m$cols],m$center,m$spread),acts)
  vs <- predict_split(valid)
  t <- m$row$threshold
  stopifnot(isTRUE(all.equal(evaluate_binary(valid[,"y"],vs,t),
                            unlist(m$row[1,7:19]))))
  s <- predict_split(test)
  saveRDS(list(id=test[,"id"],score=s,day=test[,"d"]),file.path(out,paste0("test",j,".rds")))
  windows <- list(full=rep(TRUE,nrow(test)),sep9_10=test[,"d"]<=10,
                  sep11_18=test[,"d"]>10,sep9=test[,"d"]==9,sep10=test[,"d"]==10)
  rbind(data.frame(window="validation",m$row),
        do.call(rbind,lapply(names(windows),function(k) {
          i <- windows[[k]]
          data.frame(window=k,m$row[1:6],t(evaluate_binary(test[i,"y"],s[i],t)),lr=m$row$lr)
        })))
}
results <- do.call(rbind,lapply(1:8,report))
write.csv(results,"docs/metrics.csv",row.names=FALSE)
write.csv(curve,"docs/validation.csv",row.names=FALSE)
