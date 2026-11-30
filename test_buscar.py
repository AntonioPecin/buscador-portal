from buscar import buscar_antigo, classificar


def test_classificar():
    nomes = ["Outro serviço", "Emitir guia de licenciamento anual", "x"]
    assert classificar(["Emitir Guia de Licenciamento Anual"], ["guia de licenciamento"]) == "1º lugar"
    assert classificar(nomes, ["guia de licenciamento"]) == "top 3"
    assert classificar(["a"] * 5 + ["Solicitar carteira de identidade"], ["carteira de identidade"]) == "até o 10º"
    assert classificar(nomes, ["identidade"]) == "não achou"
    assert classificar([], []) == "certo"
    assert classificar(["Solicitar conserto de cavalete"], []) == "falso positivo"
    assert classificar(["Histórico Escolar"], ["historico escolar"]) == "1º lugar"  # sem acento casa


def test_antigo_regra_eds():
    cartas = [
        {"titulo_servico": "Solicitar carteira de identidade", "nome_popular": "fazer RG", "palavra_chave": "",
         "siglaorgao": "CGP", "publico_especifico": "Cidadão"},
        {"titulo_servico": "Emitir certidão", "nome_popular": "", "palavra_chave": "", "siglaorgao": "SEFAZ",
         "publico_especifico": "Empresa"},
    ]
    assert buscar_antigo("rg", cartas)["nomes"] == ["Solicitar carteira de identidade"]
    assert buscar_antigo("indetidade", cartas)["total"] == 0           # sem tolerância a erro
    assert buscar_antigo("certidao", cartas)["nomes"] == ["Emitir certidão"]  # 2ª tentativa sem acento
    assert buscar_antigo("empresa", cartas)["nomes"] == ["Emitir certidão"]   # perfil vence
