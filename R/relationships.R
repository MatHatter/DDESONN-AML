source("R/inputs.R")
meta <- function(tag,n) {
  file <- file.path("artifacts/network",paste0(tag,".meta"))
  matrix(readBin(file,"double",n*3,endian="little"),n,3)
}
v <- meta("valid",482773)
z <- meta("test",863900)
stopifnot(sum(v[,3])==539,sum(z[,3])==1611)
evaluate <- function(study,method) {
  prefix <- if(study=="network" && method=="DDESONN") "hop" else method
  read_scores <- function(tag,n) {
    s <- sapply(42:44,function(k) {
      f <- file.path("artifacts",study,sprintf("%s-%d-%s.bin",prefix,k,tag))
      stopifnot(file.size(f)==8*n)
      readBin(f,"double",n,endian="little")
    })
    cbind(s,rowMeans(s))
  }
  valid <- read_scores("valid",nrow(v))
  # Minimum threshold rank reaching 42% recall, without breaking score ties.
  cutoffs <- apply(valid,2,function(p) c(f1=threshold_f1(v[,3],p),
      recall42=sort(p[v[,3]==1],decreasing=TRUE)[ceiling(.42*sum(v[,3]))]))
  test <- read_scores("test",nrow(z))
  windows <- list(validation=rep(TRUE,nrow(v)),full=rep(TRUE,nrow(z)),
                  sep9_10=z[,2]<=10,sep11_18=z[,2]>10)
  result <- list()
  for (i in 1:4) for (window in names(windows)) {
    keep <- windows[[window]]
    y <- if(window=="validation") v[,3] else z[keep,3]
    p <- if(window=="validation") valid[,i] else test[keep,i]
    for (rule in rownames(cutoffs)) {
      threshold <- cutoffs[rule,i]
      result[[length(result)+1]] <- data.frame(study,method,seed=c("42","43","44","ensemble")[i],
        rule,window,threshold,t(evaluate_binary(y,p,threshold)))
    }
  }
  do.call(rbind,result)
}
jobs <- expand.grid(study=c("network","relationships"),method=c("DDESONN","Keras"),stringsAsFactors=FALSE)
parts <- parallel::mclapply(1:4,function(i) evaluate(jobs$study[i],jobs$method[i]),mc.cores=3)
stopifnot(all(vapply(parts,is.data.frame,logical(1))))
rows <- do.call(rbind,parts)
write.csv(rows,"benchmark/relationships.csv",row.names=FALSE)
