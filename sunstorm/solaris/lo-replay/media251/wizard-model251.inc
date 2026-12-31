// SPDX-License-Identifier: MPL-2.0
    // Presentation rows belong to one native mount. Keep them out of the
    // builder ID index and leave unloaded pages as controller-owned slots.
    struct Roadmap251 {
        OUString help,image;
        std::deque<Part251> nodes;
        Part251* body=nullptr;
        void assemble(Part251& wizard,Part251& current,std::vector<Part251*>& rows) {
            body=nullptr;
            nodes.clear();
            if(image.isEmpty() && std::none_of(wizard.pages.begin(),wizard.pages.end(),
                [](auto* p){return !p->text.isEmpty();})) return;
            auto add=[&](int kind,Part251* parent)->Part251* {
                auto& p=nodes.emplace_back();
                p.kind=kind;p.logicalParent=p.parent=parent;
                rows.push_back(&p);
                return &p;
            };
            auto* line=add(GROUPBOX251,nullptr);
            auto* side=add(GROUPBOX251,line);
            side->layout.vertical=1;
            side->help=help;
            for(auto* page:wizard.pages) {
                if(page->text.isEmpty()) continue;
                auto* step=add(RADIO251,side);
                step->type=u"WizardStep"_ustr;
                step->id=page->id;step->text=page->text;step->help=help;
                step->active=page==&current;step->enabled=page->enabled;
            }
            if(!image.isEmpty()) {
                auto* art=add(LABEL251,side);
                art->type=u"GtkImage"_ustr;
                art->surface=std::make_unique<Surface251>();
                art->surface->name=image;
            }
            body=add(GROUPBOX251,line);
            body->layout.vertical=1;
        }
    };
    std::unique_ptr<Roadmap251> roadmap;
