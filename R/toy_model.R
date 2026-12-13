score_toy <- function(train, holdout, seed = 42L) {
  set.seed(seed)
  inputs <- function(d) cbind(amount = d$amount_cents / 10000,
                              interbank = d$interbank)
  model <- DDESONN::ddesonn_model(2L, 1L, hidden_sizes = 4L,
                                   classification_mode = "binary")
  fit <- DDESONN::ddesonn_fit(model, inputs(train), matrix(train$toy_label),
                               epochs = 2L)
  as.numeric(DDESONN::ddesonn_predict(fit, inputs(holdout))$prediction)
}
