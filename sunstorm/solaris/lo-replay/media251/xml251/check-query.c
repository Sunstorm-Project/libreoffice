/* Host-only lifecycle probe, linked to the private Redland build. */
#include <assert.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <redland.h>

static int resident(void)
{
    void *h = dlopen("librasqal-lo.so.3", RTLD_NOLOAD | RTLD_NOW);
    if (!h) return 0;
    dlclose(h);
    return 1;
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    int unused = !strcmp(argv[1],"unused");
    int missing = !strcmp(argv[1],"missing");
    int preload = !strcmp(argv[1],"preload");
    int control = !strcmp(argv[1],"control");
    assert(resident() == control);
    librdf_world *world = librdf_new_world();
    assert(world);
    librdf_world_open(world);
    assert(resident() == (preload || control));
    librdf_storage *storage = librdf_new_storage(world,"memory",NULL,NULL);
    assert(storage);
    librdf_model *model = librdf_new_model(world,storage,NULL);
    librdf_uri *base = librdf_new_uri(world,(const unsigned char*)"http://example.org/doc/");
    librdf_parser *parser = librdf_new_parser(world,"rdfxml",NULL,NULL);
    assert(model && base && parser);
    const unsigned char xml[] =
        "<rdf:RDF xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'>"
        "<rdf:Description rdf:about='content.xml'>"
        "<rdf:type rdf:resource='http://docs.oasis-open.org/ns/office/1.2/meta/odf#ContentFile'/>"
        "</rdf:Description></rdf:RDF>";
    assert(!librdf_parser_parse_string_into_model(parser,xml,base,model));
    librdf_serializer *serializer = librdf_new_serializer(world,"rdfxml",NULL,NULL);
    assert(serializer);
    unsigned char *out = librdf_serializer_serialize_model_to_string(serializer,base,model);
    assert(out && strstr((char*)out,"ContentFile"));
    librdf_free_memory(out);
    assert(resident() == (preload || control));
    for (int i=0;!unused && i<2;i++) {
        librdf_query *q = librdf_new_query(world,"sparql",NULL,
            (const unsigned char*)"ASK WHERE { <http://example.org/doc/content.xml> a <http://docs.oasis-open.org/ns/office/1.2/meta/odf#ContentFile> }",NULL);
        if (missing) {
            assert(!q && !resident() && librdf_model_size(model)==1);
            continue;
        }
        assert(q && resident());
        librdf_query_results *r = librdf_model_query_execute(model,q);
        assert(r && librdf_query_results_get_boolean(r)==1);
        librdf_free_query_results(r);
        librdf_free_query(q);
    }
    librdf_free_serializer(serializer);
    librdf_free_parser(parser);
    librdf_free_uri(base);
    librdf_free_model(model);
    librdf_free_storage(storage);
    librdf_free_world(world);
    assert(resident() == !(missing || unused));
    puts(argv[1]);
}
