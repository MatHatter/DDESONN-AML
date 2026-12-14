source("R/payment_metrics.R")
out <- "artifacts/keras140"
key <- "h24-r0.125-e128"
dir <- "research/combo140"
for(tag in c("valid","test")) {
  n <- if(tag=="valid") 482773 else 863900
  y <- read_matrix(paste0(tag,".meta"),n,3)[,3]
  a <- predictions(key,"DDESONN",tag,n)[,"ensemble"]
  b <- predictions(key,"Keras",tag,n)[,"ensemble"]
  weights <- if(tag=="valid") c(.25,.5,.75) else best$weight
  tbl <- do.call(rbind,lapply(weights,function(w) {
    p <- w*a+(1-w)*b
    cutoff <- if(tag=="valid") precision_floor(y,p) else best$cutoff
    data.frame(tag,method="DDESONN + Keras",weight=w,cutoff,t(evaluate_binary(y,p,cutoff)))
  }))
  if(tag=="valid") {
    tbl <- tbl[order(-tbl$f1,-tbl$average_precision),]
    best <- tbl[1,]
  }
  print(tbl[,c("tag","weight","precision","recall","f1")])
  write.csv(tbl,file.path(dir,paste0("pair-",tag,".csv")),row.names=FALSE)
}
