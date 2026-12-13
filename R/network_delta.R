# Positive rate differences favor the new inputs except for false-positive rate.
control <- read.csv("benchmark/keras_metrics.csv")
new <- read.csv("benchmark/network_metrics.csv")
metrics <- names(control)[5:ncol(control)]
keys <- c("window","method","seed")
paired <- merge(new,control,by=keys,suffixes=c(".new",".old"))
stopifnot(nrow(paired)==nrow(new))
delta <- paired[c(keys,"group")]
for (k in metrics) delta[[k]] <- paired[[paste0(k,".new")]]-paired[[paste0(k,".old")]]
write.csv(delta,"benchmark/network_delta.csv",row.names=FALSE)
group_name <- readLines("artifacts/network/selected.txt")
for (z in list(control,subset(new,group==group_name),subset(delta,group==group_name))) {
  print(aggregate(z[c("precision","recall","f1","average_precision")],z[c("window","method")],mean))
}
