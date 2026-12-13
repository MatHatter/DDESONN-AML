# One-at-a-time validation checks for baseline + degree + community at 32 epochs.
source("R/inputs.R")
train <- read_split("train",1862302)
valid <- read_split("valid",482773)
ref <- readRDS("artifacts/grid/4.rds")
cols <- ref$cols
v <- scale(valid[,cols],ref$center,ref$spread)
y <- valid[,"y"]
probe <- function(ratio=20,lr=.06,width=12L,seed=42L) {
  set.seed(42)
  pos <- which(train[,"y"]==1)
  neg <- sample(which(train[,"y"]==0),ratio*length(pos))
  rows <- sample(c(pos,neg))
  x <- scale(train[rows,cols],ref$center,ref$spread)
  acts <- c(rep(list(relu),length(width)),list(sigmoid))
  set.seed(seed)
  model <- ddesonn_model(ncol(x),1L,hidden_sizes=width,classification_mode="binary",
                         activation_functions=acts,activation_functions_predict=acts)
  fit <- ddesonn_fit(model,x,matrix(train[rows,"y"]),num_epochs=32L,lr=lr,
                      numeric_columns=integer(),batch_normalize_data=FALSE,
                      validation_metrics=FALSE,optimizer="adagrad",
                      best_weights_on_latest_weights_off=FALSE)
  s <- score(fit$ensemble[[1]],v,acts)
  t <- threshold_f1(y,s)
  data.frame(ratio,lr,width=paste(width,collapse="-"),seed,mean_score=mean(s),
             threshold=t,t(evaluate_binary(y,s,t)))
}
runs <- rbind(probe(),probe(5),probe(1),probe(lr=.125),probe(seed=43L),
              probe(width=c(24L,12L)))
write.csv(runs,"docs/sensitivity.csv",row.names=FALSE)
