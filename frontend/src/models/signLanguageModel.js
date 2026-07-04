class SignLanguageModel {
    constructor() {
        this.model = null;
    }

    async loadModel(modelUrl) {
        this.model = await tf.loadGraphModel(modelUrl);
    }

    async predict(inputTensor) {
        if (!this.model) {
            throw new Error("Model is not loaded. Please load the model before making predictions.");
        }
        const predictions = await this.model.predict(inputTensor);
        return predictions;
    }
}

export default SignLanguageModel;