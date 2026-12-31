# Modelli scaricati da Hugging Face a un commit preciso e verificati con sha256.
#
# Nuova versione del modello: cambiare `version`, `rev` e gli sha256. Sono gli stessi
# valori di MODEL_VERSION, MODEL_COMMIT e MODEL_FILES in tauri/src-tauri/src/model.rs.
{
  lib,
  fetchurl,
  linkFarm,
}:

let
  fetch =
    {
      repo,
      rev,
      path,
      sha256,
    }:
    fetchurl {
      url = "https://huggingface.co/${repo}/resolve/${rev}/${path}";
      inherit sha256;
    };

  version = "1.5.0";

  pii = linkFarm piiName (
    lib.mapAttrs
      (
        path: sha256:
        fetch {
          repo = "rizzoaiacademy/rizzo-pii-0.3B";
          rev = "8cc0815c52357cb9ff58cb08f139115a9d2e43c5";
          inherit path sha256;
        }
      )
      {
        "config.json" = "6b9d5bdd4a194d40fb40c53fdc302e225514cd7940d97f657c4082454ee7e91b";
        "special_tokens_map.json" = "6e3204c5a4004719c185007a745d1940471a6fb02521cfa0a00306dbb6bc5903";
        "tokenizer_config.json" = "3b66ca84514d9aacf4b90c65a61e561127c6c21d81bbf4e8ba9d46a4c15ac82d";
        "tokenizer.json" = "a0ab5772a8c5450f45a66c95985d6df2205bf09449ba7ff7bb46de034eaa118a";
        "onnx/model.onnx" = "9d0fcfa86ec0751ecb737bb51d882be723c9998d4872137570bb4b5c5a02effe";
        "onnx/model.onnx_data" = "dc7dbe401863292ebf1e7e396fd438424891b83fc6f2b877247b2550a7418b24";
      }
  );

  # Gli stessi modelli di scripts/fetch_ocr_models.py, senza il preset "accurate".
  ocr = linkFarm "rizzo-pii-ocr-models" (
    lib.concatMapAttrs
      (
        name:
        {
          repo ? "PaddlePaddle/${name}_onnx",
          rev,
          prefix ? "",
          onnx,
          yml,
        }:
        {
          "${name}/inference.onnx" = fetch {
            inherit repo rev;
            path = "${prefix}inference.onnx";
            sha256 = onnx;
          };
          "${name}/inference.yml" = fetch {
            inherit repo rev;
            path = "${prefix}inference.yml";
            sha256 = yml;
          };
        }
      )
      {
        "PP-OCRv6_small_det" = {
          rev = "28fe5895c24fd108c19eb3e8479f4ab385fbfc62";
          onnx = "d73e0058b7a8086bbd57f3d10b8bcd4ff95363f67e06e2762b5e814fe9c9410e";
          yml = "193f435274bf9f0b5f71a929bbfbcf148282df7e633b34e7c373e8f44741b516";
        };
        "PP-OCRv6_small_rec" = {
          rev = "b8f84f0b80c529de40b4fbb3544b84fa7233a513";
          onnx = "5435fd747c9e0efe15a96d0b378d5bd157e9492ed8fd80edf08f30d02fa24634";
          yml = "ab078671bb49f06228eadccd34f1bb501e157f7a047095ffb943ba81512c77d1";
        };
        "PP-OCRv6_tiny_det" = {
          rev = "2ba1506c0380b8f0b03dd142459aac66d4421f6c";
          onnx = "193bab7a04fca699a6c82e6abb5b81bdb28177f0abd4062552b04908dafb19f8";
          yml = "3ac018be6f97499a08faa3bbdeb33640968d9307f6736d152902747a9f259593";
        };
        "PP-OCRv6_tiny_rec" = {
          rev = "2612ab37152ae0a677521bae4e1e3d4fb4cf7c30";
          onnx = "9ef676d6ed3c88256a2d92c640c44f25b0c40947e111b14b8be8f594091563e6";
          yml = "66170210bad538e83fff3c4a3867e547d6bf20b50d64b20347c4b913f3034ea1";
        };
        "SLANet_plus" = {
          rev = "7dbe640e127602bf506815e822c09758de73c482";
          onnx = "7790c0c13ce064782c9d22ebeb16b4da8216f83d3ba576da962c106ef58386da";
          yml = "8a6372d3269a6f112fe13a2da7952a84da6e112c10a3146cbb43de5bd01d19fa";
        };
        "PP-DocLayout-M" = {
          repo = "rizzoaiacademy/rizzo-ocr";
          rev = "d8f333c20f76a673eb5fff26f1a4dbc5005ce4cc";
          prefix = "PP-DocLayout-M/";
          onnx = "7a1b6fe535dbda80c8545b6ce404c5f51cb56a0e9f852f9b3b25311a15224a6b";
          yml = "76aeb103310f432ea773d4a6d187e15b26d92c051c5e2875598e1d49f725d70d";
        };
      }
  );
  piiName = "rizzo-pii-0.3B-v${version}";
in
# Stessa disposizione della cartella models/ della repo.
linkFarm "rizzo-pii-models" {
  ${piiName} = pii;
  inherit ocr;
}
// {
  inherit piiName version;
}
