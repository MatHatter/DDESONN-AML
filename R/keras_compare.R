source("R/inputs.R")
out <- "artifacts/keras"
read_values <- function(name,n) {
  f <- file.path(out,name)
  stopifnot(file.size(f)==8*n)
  readBin(f,"double",n,endian="little")
}
valid <- matrix(read_values("valid.meta",482773*3),ncol=3)
test <- matrix(read_values("test.meta",863900*3),ncol=3)
stopifnot(all(valid[,2]==8),all(test[,2]>=9),sum(test[,3])==1611,sum(valid[,3])==539)
ref <- subset(read.csv("benchmark/flow_metrics.csv"),flow & epoch==128)
report <- function(method,k) {
  v <- read_values(sprintf("%s-%d-valid.bin",method,k),nrow(valid))
  threshold <- threshold_f1(valid[,3],v)
  s <- read_values(sprintf("%s-%d-test.bin",method,k),nrow(test))
  metrics <- function(window,y,p) {
    counts <- evaluate_binary(y,p,threshold)
    if (method=="DDESONN") {
      old <- ref[ref$window==window & ref$seed==k,]
      stopifnot(nrow(old)==1,abs(old$threshold-threshold)<1e-12,
                isTRUE(all.equal(counts,unlist(old[names(counts)]),tolerance=1e-12)))
    }
    data.frame(method,seed=k,window,threshold,t(counts))
  }
  early <- test[,2]<=10
  rbind(metrics("validation",valid[,3],v),metrics("full",test[,3],s),
        metrics("sep9_10",test[early,3],s[early]),
        metrics("sep11_18",test[!early,3],s[!early]))
}
rows <- do.call(rbind,lapply(42:44,function(k) rbind(report("DDESONN",k),report("Keras",k))))
write.csv(rows,"benchmark/keras_metrics.csv",row.names=FALSE)
print(subset(rows,window=="full",select=c(method,seed,tp,fp,precision,recall,f1,average_precision)))
