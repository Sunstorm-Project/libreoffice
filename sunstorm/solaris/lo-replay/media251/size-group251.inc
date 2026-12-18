struct SizeSet251 {
    VclSizeGroupMode mode;
    std::vector<Part251*> members;
};
class OwnedSizeGroup251 final : public SizeGroup {
    std::shared_ptr<FormModel251> model;
    SizeSet251& group;
public:
    OwnedSizeGroup251(std::shared_ptr<FormModel251> m,SizeSet251& g)
        :model(std::move(m)),group(g) {}
    void add_widget(weld::Widget* widget) override;
};
